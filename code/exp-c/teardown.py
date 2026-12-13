"""W4 (cleanup half): per-trial teardown and zero-residue verification.

Procedure (redesign plan 1.9): after each trial, terminate the whole
process group of the trial's topology and VERIFY that nothing survives
- no orphaned app-server, no orphaned shell children (e.g. a fixture's
`sleep 120`). A trial whose teardown leaves residue is recorded as a
measurement fault, never silently absorbed.

All process-table access goes through an injectable table so tests use
fakes.
"""
import json, os, signal, time

from injectors import RealProcessControl, _read_json

ROLES = ("supervisor", "controller", "receiver", "appserver")


def collect_pids(layout, procs):
    pids = {}
    for role in ROLES:
        pid = procs.pid_of(layout, role)
        if pid:
            pids[role] = pid
    return pids


def children_of(pid, proc_root="/proc"):
    out = []
    for name in os.listdir(proc_root):
        if not name.isdigit():
            continue
        try:
            with open(os.path.join(proc_root, name, "stat")) as f:
                parts = f.read().rsplit(") ", 1)
            ppid = int(parts[1].split(" ")[1])
            if ppid == pid:
                out.append(int(name))
        except Exception:
            continue
    return out


def descendants(pid, proc_root="/proc"):
    seen, frontier = [], [pid]
    while frontier:
        cur = frontier.pop()
        for child in children_of(cur, proc_root):
            if child not in seen:
                seen.append(child)
                frontier.append(child)
    return seen


def scan_run_dir_processes(run_dir, proc_root="/proc"):
    """Live pids whose cmdline references the run dir (catches orphans
    that no status file knows about)."""
    out = []
    for name in os.listdir(proc_root):
        if not name.isdigit():
            continue
        try:
            with open(os.path.join(proc_root, name, "cmdline"), "rb") as f:
                cmd = f.read().decode(errors="replace")
        except Exception:
            continue
        if run_dir in cmd:
            out.append(int(name))
    return out


def teardown(layout, procs=None, clock=None, sleep=None, grace_sec=5.0):
    """Terminate the trial topology and verify zero residue.
    Returns a report dict; report['residue'] == [] means clean."""
    procs = procs or RealProcessControl()
    clock = clock or time.time
    sleep = sleep or time.sleep
    known = collect_pids(layout, procs)
    all_pids = set(known.values())
    for pid in list(all_pids):
        all_pids.update(descendants(pid))
    # SIGCONT first: a SIGSTOPped controller (C-F16) must be resumable
    # before it can die.
    for pid in all_pids:
        try:
            procs.signal(pid, signal.SIGCONT)
        except Exception:
            pass
    for pid in all_pids:
        try:
            procs.signal(pid, signal.SIGTERM)
        except Exception:
            pass
    deadline = clock() + grace_sec
    while clock() < deadline:
        if not any(procs.alive(pid) for pid in all_pids):
            break
        sleep(0.1)
    survivors = [pid for pid in all_pids if procs.alive(pid)]
    for pid in survivors:
        try:
            procs.signal(pid, signal.SIGKILL)
        except Exception:
            pass
    if survivors:
        sleep(0.2)
    residue = [pid for pid in all_pids if procs.alive(pid)]
    stray = [pid for pid in scan_run_dir_processes(layout.run_dir)
             if pid not in all_pids and procs.alive(pid)]
    return {"terminated": sorted(all_pids), "known_roles": known,
            "residue": sorted(set(residue) | set(stray)),
            "clean": not residue and not stray,
            "at": clock()}

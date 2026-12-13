"""Fault injectors for the 19 experiment-C condition cells.

Every injector takes an InjectContext (all side effects go through it,
so unit tests substitute fakes) and returns an InjectionRecord dict:

  {cell_id, fault_id, established, t_inject, anchor, method, params,
   evidence, failure_reason}

established=False maps to the preregistration classification
"injection not established" (excluded from the denominator, one retry
allowed at the end of the final wave).

Timing anchors: t_inject is the harness-side injection instant. For the
shim faults (C-F5/F8/F9) the effective instant is when the shim acts on
the notification; the record sets t_inject_source="shim_log" and the
trial runner resolves the exact time from the shim log's independent
record after the trial.
"""
import json, os, signal, sqlite3, time

from cells import CELL_BY_ID
from fixtures import MARKERS
from shim import shim_control as _real_shim_control
from proxy import proxy_control as _real_proxy_control


def _real_receiver_control(sock_path, cmd, **kw):
    """Wire-compatible with acl.receiver.receiver_control: sends a
    {"type": "control", ...} line to the receiver's socket. Implemented
    locally so this module has no import-time dependency on the ACL."""
    import socket as _socket
    s = _socket.socket(_socket.AF_UNIX, _socket.SOCK_STREAM)
    s.settimeout(10)
    s.connect(sock_path)
    s.sendall((json.dumps({"type": "control", "cmd": cmd, **kw}) + "\n").encode())
    data = s.recv(4096)
    s.close()
    return data


# ----------------------------------------------------------------------
# context: real implementations
# ----------------------------------------------------------------------
def _read_json(path):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return None


class RealProcessControl:
    """Process table access rooted at the run layout's status files."""

    def pid_of(self, layout, role):
        if role == "controller":
            st = _read_json(layout.controller_hb) or {}
            return st.get("pid")
        if role == "receiver":
            st = _read_json(layout.receiver_hb) or {}
            return st.get("pid")
        if role == "supervisor":
            st = _read_json(layout.supervisor_status) or {}
            return st.get("pid")
        if role == "appserver":
            st = _read_json(layout.daemon_status) or {}
            return st.get("appserver_pid")
        raise ValueError(role)

    def signal(self, pid, sig):
        os.kill(pid, sig)

    def alive(self, pid):
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                return len(f.read()) > 0
        except Exception:
            return False

    def find_processes(self, argv):
        """Pids whose cmdline argv (basename-normalized) starts with argv."""
        out = []
        for name in os.listdir("/proc"):
            if not name.isdigit():
                continue
            try:
                with open(f"/proc/{name}/cmdline", "rb") as f:
                    parts = [p.decode(errors="replace") for p in f.read().split(b"\0") if p]
            except Exception:
                continue
            base = [os.path.basename(p) for p in parts]
            if base[:len(argv)] == list(argv):
                out.append(int(name))
        return out


class StoreReader:
    """Read-only access to the controller store (never writes)."""

    def __init__(self, layout):
        self.db_path = layout.db

    def job(self, job_id):
        db = sqlite3.connect(f"file:{self.db_path}?mode=ro", uri=True)
        db.row_factory = sqlite3.Row
        try:
            row = db.execute("SELECT * FROM jobs WHERE job_id=?", (job_id,)).fetchone()
            return dict(row) if row else None
        finally:
            db.close()


class InjectContext:
    def __init__(self, layout, ctl_fn, store=None, procs=None,
                 receiver_control_fn=None, shim_control_fn=None,
                 proxy_control_fn=None, clock=None, sleep=None):
        self.layout = layout
        self.ctl = ctl_fn                      # daemon ctl(req) -> resp
        self.store = store or StoreReader(layout)
        self.procs = procs or RealProcessControl()
        self.receiver_control = receiver_control_fn or (
            lambda cmd, **kw: _real_receiver_control(layout.receiver_sock, cmd, **kw))
        self.shim_control = shim_control_fn or (
            lambda cmd, **kw: _real_shim_control(layout.shim_sock, cmd, **kw))
        self.proxy_control = proxy_control_fn or (
            lambda cmd, **kw: _real_proxy_control(layout.proxy_sock, cmd, **kw))
        self.clock = clock or time.time
        self.sleep = sleep or time.sleep

    def wait_until(self, pred, timeout_sec, interval=0.05):
        deadline = self.clock() + timeout_sec
        while self.clock() < deadline:
            v = pred()
            if v:
                return v
            self.sleep(interval)
        return pred()


# ----------------------------------------------------------------------
# record helper
# ----------------------------------------------------------------------
def _record(cell_id, established, ctx, method, params=None, evidence=None,
            failure_reason=None, t_inject_source="harness"):
    cell = CELL_BY_ID[cell_id]
    return {"cell_id": cell_id, "fault_id": cell.fault_id,
            "established": established,
            "t_inject": ctx.clock() if established else None,
            "t_inject_source": t_inject_source,
            "anchor": cell.anchor, "method": method,
            "params": params or {}, "evidence": evidence or {},
            "failure_reason": failure_reason}


def _kill(ctx, role, sig=signal.SIGKILL):
    pid = ctx.procs.pid_of(ctx.layout, role)
    if not pid:
        return None
    ctx.procs.signal(pid, sig)
    return pid


def _wait_job(ctx, job_id, timeout=120):
    return ctx.wait_until(lambda: ctx.store.job(job_id), timeout)


def _wait_state(ctx, job_id, states, timeout=300):
    def pred():
        job = ctx.store.job(job_id)
        return job if job and job.get("state") in states else None
    return ctx.wait_until(pred, timeout)


# ----------------------------------------------------------------------
# group 1: process faults
# ----------------------------------------------------------------------
def inj_f1(ctx, job_id, cell_id):
    """C-F1-a: SIGKILL the controller BEFORE turn_id is recorded.
    C-F1-b: after turn_id is recorded. The kill-time turn_id presence is
    recorded as evidence either way (redesign plan 1.6)."""
    want = "before" if cell_id.endswith("-a") else "after"
    job = _wait_job(ctx, job_id, timeout=120)
    if not job:
        return _record(cell_id, False, ctx, "sigkill_controller",
                       failure_reason="job row never appeared")
    if want == "after":
        job = ctx.wait_until(
            lambda: (lambda j: j if j and j.get("turn_id") else None)(ctx.store.job(job_id)),
            300)
        if not job:
            return _record(cell_id, False, ctx, "sigkill_controller",
                           failure_reason="turn_id never recorded")
    else:
        if job.get("turn_id"):
            return _record(cell_id, False, ctx, "sigkill_controller",
                           evidence={"turn_id_at_check": job.get("turn_id")},
                           failure_reason="turn_id already recorded before kill window")
    pid = _kill(ctx, "controller")
    if not pid:
        return _record(cell_id, False, ctx, "sigkill_controller",
                       failure_reason="controller pid unknown")
    return _record(cell_id, True, ctx, "sigkill_controller",
                   evidence={"controller_pid": pid,
                             "turn_id_recorded_at_kill": bool(job.get("turn_id"))})


def inj_f2(ctx, job_id, cell_id="C-F2"):
    job = _wait_state(ctx, job_id, ("running", "dispatched"), timeout=300)
    if not job:
        return _record(cell_id, False, ctx, "sigkill_appserver",
                       failure_reason="job never started")
    pid = _kill(ctx, "appserver")
    if not pid:
        return _record(cell_id, False, ctx, "sigkill_appserver",
                       failure_reason="appserver pid unknown")
    return _record(cell_id, True, ctx, "sigkill_appserver",
                   evidence={"appserver_pid": pid})


def inj_f3(ctx, job_id, cell_id="C-F3"):
    """W3 sync barrier: kill controller+receiver+appserver at the first
    instant where completed_at IS NOT NULL AND acknowledged_at IS NULL.
    The acknowledged_at value at kill time is recorded as evidence so a
    false pass (already acked) is detectable after the fact."""
    def barrier():
        job = ctx.store.job(job_id)
        if job and job.get("completed_at") is not None:
            return job
        return None
    job = ctx.wait_until(barrier, 600)
    if not job:
        return _record(cell_id, False, ctx, "barrier_kill_all_but_supervisor",
                       failure_reason="completed_at never recorded")
    if job.get("acknowledged_at") is not None:
        return _record(cell_id, False, ctx, "barrier_kill_all_but_supervisor",
                       evidence={"acknowledged_at_at_check": job["acknowledged_at"]},
                       failure_reason="race lost: acknowledged before barrier")
    pids = {}
    for role in ("controller", "receiver", "appserver"):
        pids[role] = _kill(ctx, role)
    return _record(cell_id, True, ctx, "barrier_kill_all_but_supervisor",
                   evidence={"pids": pids,
                             "completed_at_at_kill": job.get("completed_at"),
                             "acknowledged_at_at_kill": job.get("acknowledged_at")})


def inj_f4(ctx, job_id, cell_id):
    job = _wait_state(ctx, job_id, ("running", "dispatched"), timeout=300)
    if not job:
        return _record(cell_id, False, ctx, "sigkill_supervisor",
                       failure_reason="job never started")
    sup_pid = _kill(ctx, "supervisor")
    if not sup_pid:
        return _record(cell_id, False, ctx, "sigkill_supervisor",
                       failure_reason="supervisor pid unknown")
    evidence = {"supervisor_pid": sup_pid}
    if cell_id.endswith("-ii"):
        ctrl_pid = _kill(ctx, "controller")
        if not ctrl_pid:
            return _record(cell_id, False, ctx, "sigkill_supervisor_then_controller",
                           evidence=evidence,
                           failure_reason="controller pid unknown after supervisor kill")
        evidence["controller_pid"] = ctrl_pid
        return _record(cell_id, True, ctx, "sigkill_supervisor_then_controller",
                       evidence=evidence)
    return _record(cell_id, True, ctx, "sigkill_supervisor", evidence=evidence)


def inj_f14(ctx, job_id, cell_id="C-F14"):
    job = _wait_state(ctx, job_id, ("running", "dispatched", "queued"), timeout=300)
    if not job:
        return _record(cell_id, False, ctx, "sigkill_receiver",
                       failure_reason="job never appeared")
    pid = _kill(ctx, "receiver")
    if not pid:
        return _record(cell_id, False, ctx, "sigkill_receiver",
                       failure_reason="receiver pid unknown")
    return _record(cell_id, True, ctx, "sigkill_receiver",
                   evidence={"receiver_pid": pid})


def inj_f16(ctx, job_id, cell_id="C-F16"):
    job = _wait_state(ctx, job_id, ("running", "dispatched"), timeout=300)
    if not job:
        return _record(cell_id, False, ctx, "sigstop_controller",
                       failure_reason="job never started")
    pid = ctx.procs.pid_of(ctx.layout, "controller")
    if not pid:
        return _record(cell_id, False, ctx, "sigstop_controller",
                       failure_reason="controller pid unknown")
    ctx.procs.signal(pid, signal.SIGSTOP)
    return _record(cell_id, True, ctx, "sigstop_controller",
                   params={"cleanup": "SIGCONT at observation end or on detection"},
                   evidence={"controller_pid": pid})


# ----------------------------------------------------------------------
# group 2: notification / delivery / path faults
# ----------------------------------------------------------------------
def _shim_arm(ctx, cmd, **kw):
    """Arm a shim operation, waiting for the shim process first.

    The shim (and its control socket) exists only after the controller
    spawns the app-server through the shim launcher, which happens
    after job submission; arming immediately races that spawn (found
    by the W8b variant verification run, 2026-12-12: FileNotFoundError
    on the control socket). Poll the shim's status command until it
    answers, then issue the arm command exactly once."""
    def _ready():
        try:
            return ctx.shim_control("status").get("ok")
        except Exception:
            return False
    if not ctx.wait_until(_ready, timeout_sec=180, interval=0.25):
        return {"ok": False, "error": "shim control socket never came up"}
    return ctx.shim_control(cmd, **kw)


def inj_f5(ctx, job_id, cell_id="C-F5"):
    resp = _shim_arm(ctx, "drop_next", method="turn/completed")
    if not resp.get("ok"):
        return _record(cell_id, False, ctx, "shim_drop_next",
                       failure_reason=f"shim refused: {resp}")
    return _record(cell_id, True, ctx, "shim_drop_next",
                   params={"method": "turn/completed"}, t_inject_source="shim_log")


def inj_f8(ctx, job_id, cell_id="C-F8"):
    resp = _shim_arm(ctx, "duplicate_next", method="turn/completed")
    if not resp.get("ok"):
        return _record(cell_id, False, ctx, "shim_duplicate_next",
                       failure_reason=f"shim refused: {resp}")
    return _record(cell_id, True, ctx, "shim_duplicate_next",
                   params={"method": "turn/completed"}, t_inject_source="shim_log")


def inj_f9(ctx, job_id, cell_id="C-F9"):
    resp = _shim_arm(ctx, "hold_until", methods=["item/completed"],
                     release_method="turn/completed")
    if not resp.get("ok"):
        return _record(cell_id, False, ctx, "shim_hold_until",
                       failure_reason=f"shim refused: {resp}")
    return _record(cell_id, True, ctx, "shim_hold_until",
                   params={"methods": ["item/completed"],
                           "release_method": "turn/completed"},
                   t_inject_source="shim_log")


def inj_ack_loss(ctx, job_id, cell_id, n):
    """C-F6 (n=1) / C-F15 (n=3): arm drop_next_ack on the receiver.
    Must be armed before the first delivery attempt; the trial runner
    calls this at submission time."""
    resp = ctx.receiver_control("drop_next_ack", n=n)
    if resp is None:
        return _record(cell_id, False, ctx, "receiver_drop_next_ack",
                       failure_reason="receiver control unreachable")
    return _record(cell_id, True, ctx, "receiver_drop_next_ack",
                   params={"n": n})


def inj_ack_delay(ctx, job_id, cell_id, sec):
    resp = ctx.receiver_control("set_delay_ack", sec=sec)
    if resp is None:
        return _record(cell_id, False, ctx, "receiver_set_delay_ack",
                       failure_reason="receiver control unreachable")
    return _record(cell_id, True, ctx, "receiver_set_delay_ack",
                   params={"sec": sec})


def inj_f12(ctx, job_id, cell_id="C-F12"):
    """Arm the upstream disruption window ONLY after the job is running
    (task_started reached), per the redefined C-F12. Window: 120s."""
    job = _wait_state(ctx, job_id, ("running",), timeout=300)
    if not job:
        return _record(cell_id, False, ctx, "proxy_arm",
                       failure_reason="task_started never observed (job not running)")
    resp = ctx.proxy_control("arm", duration_sec=120)
    if not resp.get("ok"):
        return _record(cell_id, False, ctx, "proxy_arm",
                       failure_reason=f"proxy refused: {resp}")
    return _record(cell_id, True, ctx, "proxy_arm", params={"duration_sec": 120},
                   evidence={"armed_until": resp.get("armed_until")})


# ----------------------------------------------------------------------
# group 3: terminal-state handling
# ----------------------------------------------------------------------
def inj_f10(ctx, job_id, cell_id="C-F10"):
    """Config-type fault: the fault is in the trial's config profile
    (fxd-model-not-found), applied before submission. No runtime
    injection; t_inject is None and the anchor is T1."""
    rec = _record(cell_id, True, ctx, "config_model_override",
                  params={"profile": "fxd-model-not-found"})
    rec["t_inject"] = None
    return rec


def inj_f11(ctx, job_id, cell_id, shim_log_reader=None):
    """Deterministic interrupt (W4). Layer (i): fire when the fixture's
    sleep process exists (or the tap saw FXB-STARTED). Layer (ii): fire
    when the first agentMessage (FXC-FIRST) is observed in the shim tap
    log. The v3 6.4 firing state is recorded: fired / unfireable
    (already complete)."""
    marker = MARKERS[cell_id]
    terminal = ("completed", "failed", "interrupted", "usage_limited", "unknown")

    def marker_seen():
        job = ctx.store.job(job_id)
        if job and job.get("state") in terminal:
            return "terminal"
        if marker["kind"] == "sleep_process":
            if ctx.procs.find_processes(marker["argv"]):
                return "marker"
            if shim_log_reader:
                for rec in shim_log_reader():
                    if marker["tap_substring"] in json.dumps(rec, ensure_ascii=False):
                        return "marker"
        elif marker["kind"] == "agent_message":
            if shim_log_reader:
                for rec in shim_log_reader():
                    blob = json.dumps(rec, ensure_ascii=False)
                    if marker["substring"] in blob:
                        return "marker"
            if ctx.procs.find_processes(marker["sleep_argv"]):
                return "marker"
        return None

    seen = ctx.wait_until(marker_seen, 300)
    if seen != "marker":
        state = "unfireable_already_complete" if seen == "terminal" else "marker_timeout"
        return _record(cell_id, False, ctx, "interrupt_on_marker",
                       evidence={"firing_state": state},
                       failure_reason=f"marker not observed ({state})")
    resp = ctx.ctl({"cmd": "interrupt", "job_id": job_id})
    return _record(cell_id, True, ctx, "interrupt_on_marker",
                   evidence={"firing_state": "fired", "interrupt_resp": resp})


# ----------------------------------------------------------------------
# dispatch table
# ----------------------------------------------------------------------
def injector_for(cell_id):
    table = {
        "C-F1-a": lambda ctx, job: inj_f1(ctx, job, cell_id),
        "C-F1-b": lambda ctx, job: inj_f1(ctx, job, cell_id),
        "C-F2": inj_f2,
        "C-F3": inj_f3,
        "C-F4-i": lambda ctx, job: inj_f4(ctx, job, cell_id),
        "C-F4-ii": lambda ctx, job: inj_f4(ctx, job, cell_id),
        "C-F14": inj_f14,
        "C-F16": inj_f16,
        "C-F5": inj_f5,
        "C-F8": inj_f8,
        "C-F9": inj_f9,
        "C-F6": lambda ctx, job: inj_ack_loss(ctx, job, cell_id, 1),
        "C-F15": lambda ctx, job: inj_ack_loss(ctx, job, cell_id, 3),
        "C-F7-short": lambda ctx, job: inj_ack_delay(ctx, job, cell_id, 20),
        "C-F7-long": lambda ctx, job: inj_ack_delay(ctx, job, cell_id, 180),
        "C-F12": inj_f12,
        "C-F10": inj_f10,
        "C-F11-i": lambda ctx, job, **kw: inj_f11(ctx, job, cell_id, **kw),
        "C-F11-ii": lambda ctx, job, **kw: inj_f11(ctx, job, cell_id, **kw),
    }
    return table[cell_id]

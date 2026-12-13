#!/usr/bin/env python3
"""W8b-2 driver for experiment C (pre-freeze, out of denominator).

Front-loaded execution of the run reserved in
protocol/experiment-c-w8b2-reservation-20261212.md: the quota probe
(drills/exp-c/quota_probe.py, 2026-12-12 18:20 JST) confirmed recovery
ahead of the presumed 2026-12-13 09:00 JST reset, so the reserved
procedure runs now, unchanged in content.

Purpose: close AG re-confirmation Major #2 (the section 5.1-2
real-stack confirmation previously held only under usage-limited
failed turns). Two NORMAL-turn trials on the W6 periodic-reconcile
variant (P = 300 s), isolated production topology:

  Trial 1 (W8B2-C-F5-VARIANT): C-F5 cell machinery (FX-A + shim drop
    of turn/completed) against a turn that completes NORMALLY.
    Verifies the periodic reconcile recovers the dropped completion,
    the completed job's result_items payload (final agentMessage
    FXA-DONE) is persisted to the receiver without loss, and ACK
    completes. (AG point (i); the original C-F5 / M5 scenario.)
  Trial 2 (W8B2-RUNNING-NOINTERFERE): a no-fault FX-B job kept
    RUNNING across at least one periodic-reconcile cycle firing, with
    the shim in passthrough in the path. Verifies no mis-detection /
    no interference with the in-flight job, normal completion via the
    notification path afterwards, and a clean end-to-end shim run
    after the H6 / H7 fixes. (AG points (ii) and (iii).)

Both trials are OUTSIDE the preregistration denominator (verification
枠, FREEZE-READY section 3.1). Not the experiment-C main run.

Outputs (under <repo>/[MASKED]):
  ledger.jsonl / w8b2-analysis.jsonl / trials/<trial_id>/
"""
import json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.expanduser("[MASKED]"))

from cells import CELL_BY_ID
from fixtures import FIXTURES, check_completion
from scheduler import TrialLedger
from trial_runner import TrialRunner, RealStack
from shim import read_shim_log

REPO = os.path.expanduser("[MASKED]")
RUN_ID = "w8b2-20261212"


def fault_spec(cell_id, trial_id):
    cell = CELL_BY_ID[cell_id]
    return {"trial_id": trial_id, "wave": 0, "kind": "fault",
            "cell_id": cell.cell_id, "fault_id": cell.fault_id,
            "fixture": cell.fixture, "config_profile": cell.config_profile,
            "needs_shim": cell.needs_shim, "m8_sec": cell.m8_sec,
            "anchor": cell.anchor, "is_retry": False}


def read_cycles(trial_dir):
    path = os.path.join(trial_dir, "reconcile-cycles.jsonl")
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def snapshot(stack, job_id, trial_dir):
    job = stack.job(job_id) or {}
    info = stack.receiver_info(job_id)
    return {
        "state": job.get("state"),
        "turn_status": job.get("turn_status"),
        "completed_at": job.get("completed_at"),
        "acknowledged_at": job.get("acknowledged_at"),
        "delivery_attempts": info.get("send_attempts"),
        "receiver_saved": info.get("saved"),
        "processed_count": info.get("processed_count"),
        "duplicate_deliveries": info.get("duplicate_deliveries"),
        "reconcile_cycles_so_far": len(read_cycles(trial_dir)),
    }


def run_trial_2(run_root, eff_root, ledger, analysis_path):
    """Variant + passthrough shim: FX-B job running across >=1
    reconcile cycle; no interference; normal completion afterwards."""
    trial_id = "W8B2-RUNNING-NOINTERFERE"
    spec = {"trial_id": trial_id, "wave": 0, "kind": "control",
            "cell_id": None, "control_group": None, "fault_id": None,
            "fixture": "FX-B", "config_profile": "periodic-reconcile",
            "needs_shim": "passthrough", "m8_sec": None, "anchor": None,
            "is_retry": False}
    trial_dir = os.path.join(eff_root, "trials", trial_id)
    stack = RealStack(trial_dir, spec)
    record = {"trial_id": trial_id, "wave": 0, "kind": "running_job_control",
              "cell_id": None, "fixture": "FX-B",
              "config_profile": "periodic-reconcile",
              "needs_shim": "passthrough", "is_retry": False,
              "started_at": time.time()}
    analysis = None
    try:
        t0 = time.time()
        stack.start()
        record["stack_started_at"] = t0
        # Submit FX-B at t0+180 s so the job (expected ~150 s) is still
        # running when the first reconcile cycle fires (~t0+300 s).
        while time.time() < t0 + 180:
            time.sleep(1.0)
        t_submit = time.time()
        job_id = stack.submit(FIXTURES["FX-B"]["prompt"],
                              idempotency_key=trial_id)
        record["job_id"] = job_id
        record["submitted_at"] = t_submit
        # Poll every second: log state transitions; snapshot at the
        # first cycle firing and just after it (job should be running
        # and untouched at both).
        transitions = []
        last_state = None
        snap_at_cycle = None
        snap_after_cycle = None
        cycle_time = None
        deadline = t0 + 1500
        job = None
        while time.time() < deadline:
            job = stack.job(job_id)
            st = (job or {}).get("state")
            if st != last_state:
                transitions.append({"at": time.time(), "state": st,
                                    "turn_status": (job or {}).get("turn_status")})
                last_state = st
            cycles = read_cycles(trial_dir)
            if cycles and cycle_time is None:
                cycle_time = cycles[0]["at"]
                snap_at_cycle = snapshot(stack, job_id, trial_dir)
            if cycle_time is not None and snap_after_cycle is None \
                    and time.time() > cycle_time + 5:
                snap_after_cycle = snapshot(stack, job_id, trial_dir)
            if job and job.get("state") in ("completed", "failed",
                                            "interrupted", "usage_limited") \
                    and job.get("acknowledged_at") is not None \
                    and snap_after_cycle is not None:
                break
            time.sleep(1.0)
        record["state_transitions"] = transitions
        record["first_cycle_at"] = cycle_time
        record["snapshot_at_first_cycle"] = snap_at_cycle
        record["snapshot_after_first_cycle"] = snap_after_cycle
        final = snapshot(stack, job_id, trial_dir)
        record["snapshot_final"] = final
        record["job_final"] = job
        cycles = read_cycles(trial_dir)
        record["reconcile_cycles"] = cycles
        # state of the job at the first cycle firing (from transitions)
        state_at_cycle = None
        if cycle_time is not None:
            for tr in transitions:
                if tr["at"] <= cycle_time:
                    state_at_cycle = tr["state"]
                else:
                    break
        ok_fx, fx_detail = check_completion("FX-B", job)
        record["fixture_check"] = {"ok": ok_fx, "detail": fx_detail}
        ack_delta = None
        if final.get("acknowledged_at") and final.get("completed_at"):
            ack_delta = final["acknowledged_at"] - final["completed_at"]
        shim_actions = []
        shim_methods = []
        try:
            for rec in read_shim_log(stack.layout.shim_log):
                if rec.get("action"):
                    shim_actions.append(rec.get("action"))
                if rec.get("method"):
                    shim_methods.append(rec.get("method"))
        except Exception:
            pass
        record["shim_actions"] = shim_actions
        undisturbed = bool(
            cycle_time is not None
            and state_at_cycle not in ("completed", "failed",
                                      "interrupted", "usage_limited")
            and snap_at_cycle is not None
            and snap_at_cycle.get("completed_at") is None
            and snap_at_cycle.get("receiver_saved") is False
            and snap_at_cycle.get("processed_count") == 0
            and snap_after_cycle is not None
            and snap_after_cycle.get("completed_at") is None
            and snap_after_cycle.get("receiver_saved") is False)
        normal_finish = bool(
            final.get("turn_status") == "completed"
            and ok_fx
            and ack_delta is not None and ack_delta < 60
            and final.get("processed_count") == 1
            and final.get("duplicate_deliveries") == 0)
        shim_clean = bool(
            "turn/completed" in shim_methods
            and not any(a in ("dropped", "duplicated", "held")
                        for a in shim_actions))
        analysis = {
            "trial_id": trial_id, "analysis": "running_job_non_interference",
            "first_cycle_at": cycle_time,
            "job_state_at_first_cycle": state_at_cycle,
            "running_job_undisturbed": undisturbed,
            "turn_status_final": final.get("turn_status"),
            "fixture_completion_ok": ok_fx,
            "ack_minus_completed_sec": ack_delta,
            "normal_notification_path_finish": normal_finish,
            "shim_end_to_end_clean": shim_clean,
            "shim_actions": shim_actions,
            "delivery_attempts": final.get("delivery_attempts"),
            "processed_count": final.get("processed_count"),
            "reconcile_cycles_observed": len(cycles),
            "trial_ok": bool(undisturbed and normal_finish and shim_clean),
        }
        record["classification"] = (
            "running_job_non_interference_ok" if analysis["trial_ok"]
            else "running_job_non_interference_FAILED")
    finally:
        residue = stack.teardown()
        record["teardown"] = residue
        record["finished_at"] = time.time()
        ledger.append(record)
    with open(analysis_path, "a") as f:
        f.write(json.dumps(analysis, ensure_ascii=False, default=str) + "\n")
    return analysis


def main():
    run_root = os.path.join(REPO, "hidden", "exp-c-runs", RUN_ID)
    os.makedirs(os.path.join(run_root, "trials"), exist_ok=True)
    link_base = os.path.expanduser("~/xc-exp-c")
    target = os.path.join(REPO, "hidden", "exp-c-runs")
    if os.path.islink(link_base):
        if os.path.realpath(link_base) != os.path.realpath(target):
            raise RuntimeError(f"{link_base} points elsewhere; refusing")
    elif os.path.exists(link_base):
        raise RuntimeError(f"{link_base} exists and is not a symlink")
    else:
        os.symlink(target, link_base)
    eff_root = os.path.join(link_base, RUN_ID)
    os.makedirs(os.path.join(eff_root, "trials"), exist_ok=True)

    ledger = TrialLedger(os.path.join(run_root, "ledger.jsonl"))
    analysis_path = os.path.join(run_root, "w8b2-analysis.jsonl")

    # ---- Trial 1: C-F5 drop against a NORMALLY completed turn ----
    spec_a = fault_spec("C-F5", "W8B2-C-F5-VARIANT")

    def factory(spec):
        return RealStack(os.path.join(eff_root, "trials", spec["trial_id"]), spec)

    runner = TrialRunner(factory, ledger)
    print(f"[w8b2] starting {spec_a['trial_id']} (C-F5 drop, variant P=300s, "
          f"normal turn expected)", flush=True)
    record_a = runner.run_trial(spec_a)
    job_a = record_a.get("job_final") or {}
    ok_fx, fx_detail = check_completion("FX-A", job_a)
    # receiver-side payload integrity, read back from the trial's store
    info_a = {}
    try:
        stack_tmp = RealStack.__new__(RealStack)
        from topology import RunLayout
        stack_tmp.layout = RunLayout(os.path.join(eff_root, "trials",
                                                  spec_a["trial_id"]))
        info_a = stack_tmp.receiver_info(record_a.get("job_id"))
    except Exception as e:
        info_a = {"error": str(e)}
    analysis_a = {
        "trial_id": spec_a["trial_id"], "analysis": "cf5_variant_drop_normal_turn",
        "classification": record_a.get("classification"),
        "metrics": record_a.get("metrics"),
        "injection": record_a.get("injection"),
        "turn_status": job_a.get("turn_status"),
        "state": job_a.get("state"),
        "fixture_completion_ok": ok_fx, "fixture_detail": fx_detail,
        "receiver_info": info_a,
        "acknowledged_at": job_a.get("acknowledged_at"),
        "completed_at": job_a.get("completed_at"),
        "trial_ok": bool(
            job_a.get("turn_status") == "completed" and ok_fx
            and record_a.get("classification") == "recovered"
            and info_a.get("saved") is True
            and info_a.get("processed_count") == 1
            and info_a.get("duplicate_deliveries") == 0),
    }
    with open(analysis_path, "a") as f:
        f.write(json.dumps(analysis_a, ensure_ascii=False, default=str) + "\n")
    print(f"[w8b2] finished {spec_a['trial_id']}: "
          f"classification={record_a.get('classification')} "
          f"turn_status={job_a.get('turn_status')} trial_ok={analysis_a['trial_ok']}",
          flush=True)
    if job_a.get("state") == "usage_limited":
        print("[w8b2] QUOTA_HALT: trial 1 ended usage_limited; "
              "skipping trial 2.", flush=True)
        print(json.dumps({"trial_1": analysis_a}, ensure_ascii=False, default=str))
        return

    # ---- Trial 2: running-job non-interference + shim end-to-end ----
    print("[w8b2] starting W8B2-RUNNING-NOINTERFERE", flush=True)
    analysis_b = run_trial_2(run_root, eff_root, ledger, analysis_path)
    print(f"[w8b2] finished W8B2-RUNNING-NOINTERFERE: "
          f"trial_ok={analysis_b['trial_ok']}", flush=True)
    print(json.dumps({"trial_1": analysis_a, "trial_2": analysis_b},
                     ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()

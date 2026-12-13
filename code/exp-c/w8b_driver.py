#!/usr/bin/env python3
"""W8b verification driver for experiment C (pre-freeze, out of
denominator).

Purpose: FREEZE-READY section 5.1-2 (a J-C5 audit condition) requires,
BEFORE the period P of the W6 periodic-reconcile variant is fixed, a
real-stack confirmation that
  (A) a dropped turn/completed notification is recovered by the
      variant's periodic reconcile (P = 300 s) on the isolated
      production topology, and
  (B) the variant causes no side effects on a normal (no-fault) job:
      no spurious redelivery, no extra processing, no state change
      when a periodic reconcile cycle fires after normal completion.

Both trials are OUTSIDE the preregistration denominator (exploration /
verification枠, FREEZE-READY section 3.1). Trial A reuses the C-F5 cell
machinery (TrialRunner + inj_f5 shim drop). Trial B drives RealStack
directly so the stack can be held past the first reconcile cycle.

Outputs (under <repo>/[MASKED]):
  ledger.jsonl       trial records (append-only)
  w8b-analysis.jsonl derived analyses (snapshots, comparisons)
  trials/<trial_id>/ per-trial isolated run dirs
"""
import json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.expanduser("[MASKED]"))

from cells import CELL_BY_ID
from fixtures import FIXTURES
from scheduler import TrialLedger
from trial_runner import TrialRunner, RealStack

REPO = os.path.expanduser("[MASKED]")
RUN_ID = "w8b-20261212"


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


def run_trial_b(run_root, eff_root, ledger, analysis_path):
    """Variant control: normal FX-A job on the periodic-reconcile
    variant, held past >=1 reconcile cycle; snapshots compared."""
    trial_id = "W8B-CTRL-VARIANT"
    spec = {"trial_id": trial_id, "wave": 0, "kind": "control",
            "cell_id": None, "control_group": None, "fault_id": None,
            "fixture": "FX-A", "config_profile": "periodic-reconcile",
            "needs_shim": None, "m8_sec": None, "anchor": None,
            "is_retry": False}
    trial_dir = os.path.join(eff_root, "trials", trial_id)
    stack = RealStack(trial_dir, spec)
    record = {"trial_id": trial_id, "wave": 0, "kind": "control_variant",
              "cell_id": None, "fixture": "FX-A",
              "config_profile": "periodic-reconcile", "is_retry": False,
              "started_at": time.time()}
    try:
        t0 = time.time()
        stack.start()
        record["stack_started_at"] = t0
        job_id = stack.submit(FIXTURES["FX-A"]["prompt"],
                              idempotency_key=trial_id)
        record["job_id"] = job_id
        # Wait for finalization + ACK via the NORMAL notification path
        # (no drop is armed in this trial). Any terminal state is
        # accepted: the side-effect property under test (a later
        # periodic reconcile changes nothing about a finalized job)
        # does not depend on the turn's outcome. The 2026-12-12 run
        # took place while the account was usage-limited, so the turn
        # itself ended usage_limited; that is recorded, not hidden.
        deadline = time.time() + 300
        job = None
        while time.time() < deadline:
            job = stack.job(job_id)
            if job and job.get("state") in ("completed", "failed",
                                            "interrupted", "usage_limited") \
                    and job.get("acknowledged_at") is not None:
                break
            time.sleep(1.0)
        snap1 = snapshot(stack, job_id, trial_dir)
        record["snapshot_after_normal_completion"] = snap1
        # hold until at least one periodic reconcile cycle has fired
        deadline = t0 + 480
        cycles = read_cycles(trial_dir)
        while len(cycles) < 1 and time.time() < deadline:
            time.sleep(2.0)
            cycles = read_cycles(trial_dir)
        record["reconcile_cycles"] = cycles
        snap2 = snapshot(stack, job_id, trial_dir)
        record["snapshot_after_reconcile_cycle"] = snap2
        keys = ("state", "turn_status", "completed_at", "acknowledged_at",
                "delivery_attempts", "receiver_saved", "processed_count",
                "duplicate_deliveries")
        unchanged = all(snap1.get(k) == snap2.get(k) for k in keys)
        first_cycle_at = cycles[0]["at"] if cycles else None
        ack_before_first_cycle = (
            snap1.get("acknowledged_at") is not None
            and first_cycle_at is not None
            and snap1["acknowledged_at"] < first_cycle_at)
        analysis = {
            "trial_id": trial_id, "analysis": "variant_control_side_effects",
            "terminal_state": snap1.get("state"),
            "turn_status": snap1.get("turn_status"),
            "normal_completion_acked": snap1.get("acknowledged_at") is not None,
            "ack_minus_completed_sec": (
                snap1["acknowledged_at"] - snap1["completed_at"])
            if snap1.get("acknowledged_at") and snap1.get("completed_at") else None,
            "delivery_attempts": snap1.get("delivery_attempts"),
            "processed_count": snap1.get("processed_count"),
            "reconcile_cycles_observed": len(cycles),
            "first_cycle_at": first_cycle_at,
            "ack_before_first_cycle": ack_before_first_cycle,
            "state_unchanged_after_cycle": unchanged,
            "cycle_notes": [c.get("note") for c in cycles],
            "side_effects_free": bool(
                unchanged and ack_before_first_cycle
                and snap1.get("delivery_attempts") == 1
                and snap1.get("processed_count") == 1
                and all(c.get("note") == "reconcile" for c in cycles)),
        }
        record["classification"] = (
            "variant_control_ok" if analysis["side_effects_free"]
            else "variant_control_side_effects_observed")
    finally:
        residue = stack.teardown()
        record["teardown"] = residue
        record["finished_at"] = time.time()
        ledger.append(record)
    with open(analysis_path, "a") as f:
        f.write(json.dumps(analysis, ensure_ascii=False, default=str) + "\n")
    return analysis


def main():
    trial_b_only = "--trial-b-only" in sys.argv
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
    analysis_path = os.path.join(run_root, "w8b-analysis.jsonl")

    if trial_b_only:
        print("[w8b] starting W8B-CTRL-VARIANT (trial B only)", flush=True)
        analysis_b = run_trial_b(run_root, eff_root, ledger, analysis_path)
        print(f"[w8b] finished W8B-CTRL-VARIANT: {analysis_b}", flush=True)
        print(json.dumps({"trial_b": analysis_b}, ensure_ascii=False,
                         default=str))
        return

    # ---- Trial A: C-F5 drop on the variant stack ----
    spec_a = fault_spec("C-F5", "W8B-C-F5-VARIANT-R3")

    def factory(spec):
        return RealStack(os.path.join(eff_root, "trials", spec["trial_id"]), spec)

    runner = TrialRunner(factory, ledger)
    print(f"[w8b] starting {spec_a['trial_id']} (C-F5 drop, variant P=300s)",
          flush=True)
    record_a = runner.run_trial(spec_a)
    job_a = record_a.get("job_final") or {}
    analysis_a = {"trial_id": spec_a["trial_id"], "analysis": "cf5_variant_drop",
                  "classification": record_a.get("classification"),
                  "metrics": record_a.get("metrics"),
                  "injection": record_a.get("injection"),
                  "acknowledged_at": job_a.get("acknowledged_at"),
                  "completed_at": job_a.get("completed_at"),
                  "delivery_attempts": job_a.get("delivery_attempts")}
    with open(analysis_path, "a") as f:
        f.write(json.dumps(analysis_a, ensure_ascii=False, default=str) + "\n")
    print(f"[w8b] finished {spec_a['trial_id']}: "
          f"classification={record_a.get('classification')}", flush=True)
    if job_a.get("state") == "usage_limited":
        print("[w8b] QUOTA_HALT: trial A ended usage_limited; "
              "skipping trial B (v3 5.9 analogue).", flush=True)
        print(json.dumps({"trial_a": analysis_a}, ensure_ascii=False, default=str))
        return

    # ---- Trial B: variant control / side-effect check ----
    print("[w8b] starting W8B-CTRL-VARIANT (hold past one reconcile cycle)",
          flush=True)
    analysis_b = run_trial_b(run_root, eff_root, ledger, analysis_path)
    print(f"[w8b] finished W8B-CTRL-VARIANT: {analysis_b}", flush=True)
    print(json.dumps({"trial_a": analysis_a, "trial_b": analysis_b},
                     ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()

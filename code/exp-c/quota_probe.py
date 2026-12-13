#!/usr/bin/env python3
"""Quota recovery probe for experiment C (v3 section 5.9 applied to C,
per protocol/experiment-c-driver-design-20261212.md section 4).

Submits ONE fixed minimal job through the experiment-C harness
(isolated topology, control configuration, same execution model / CLI
and same ACL submission route as the measurement itself) and judges
recovery by the affirmative definition:

  recovered  <=>  the probe turn terminates with
                  turn_status == completed AND a non-empty valid
                  output is obtained (the fixed reply text present
                  in the job's recorded result_items).

Fixed prompt (verbatim, driver design section 4):
  "Reply with exactly: PROBE-OK-EXP-C"
Timeout: 60 s from submission. A usage_limited terminal, any other
error, or a timeout is NOT recovery. The probe is not an experiment
trial and never enters any denominator.

Primary record: <run-dir>/probe-record.json (also printed to stdout).
"""
import json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.expanduser("[MASKED]"))

from trial_runner import RealStack
from fixtures import _agent_messages

REPO = os.path.expanduser("[MASKED]")
PROBE_PROMPT = "Reply with exactly: PROBE-OK-EXP-C"
PROBE_TIMEOUT_SEC = 60.0
RUN_ID = sys.argv[1] if len(sys.argv) > 1 else "quota-probe-20261212"
TRIAL_ID = "QUOTA-PROBE-20261212-1"


def main():
    run_root = os.path.join(REPO, "hidden", "exp-c-runs", RUN_ID)
    os.makedirs(os.path.join(run_root, "trials"), exist_ok=True)
    # Short-path base for AF_UNIX sockets (same pattern as w8b_driver).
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
    trial_dir = os.path.join(eff_root, "trials", TRIAL_ID)
    os.makedirs(trial_dir, exist_ok=True)

    spec = {"trial_id": TRIAL_ID, "wave": 0, "kind": "control",
            "cell_id": None, "control_group": None, "fault_id": None,
            "fixture": None, "config_profile": "default",
            "needs_shim": None, "m8_sec": None, "anchor": None,
            "is_retry": False}
    record = {"trial_id": TRIAL_ID, "kind": "quota_probe",
              "spec_source": "v3 5.9 via experiment-c-driver-design s4",
              "probe_prompt": PROBE_PROMPT,
              "probe_timeout_sec": PROBE_TIMEOUT_SEC,
              "config_profile": "default",
              "started_at": time.time()}
    stack = RealStack(trial_dir, spec)
    try:
        stack.start()
        record["stack_started_at"] = time.time()
        t_submit = time.time()
        job_id = stack.submit(PROBE_PROMPT, idempotency_key=TRIAL_ID)
        record["job_id"] = job_id
        record["submitted_at"] = t_submit
        deadline = t_submit + PROBE_TIMEOUT_SEC
        job = None
        while True:
            job = stack.job(job_id)
            if job and job.get("state") in ("completed", "failed",
                                            "interrupted", "usage_limited"):
                # give result_items a brief moment to be the final form
                break
            if time.time() >= deadline:
                break
            time.sleep(0.5)
        record["observed_at"] = time.time()
        record["job_final"] = job
        info = stack.receiver_info(job_id)
        record["receiver_info"] = info
        msgs = _agent_messages(job) if job else []
        record["agent_messages"] = msgs
        turn_status = (job or {}).get("turn_status")
        state = (job or {}).get("state")
        valid_output = any("PROBE-OK-EXP-C" in m for m in msgs)
        record["turn_status"] = turn_status
        record["state"] = state
        record["valid_output"] = valid_output
        record["recovered"] = bool(turn_status == "completed" and valid_output)
        if state == "usage_limited" or turn_status == "usage_limited":
            record["verdict_reason"] = "usage_limited terminal: NOT recovered"
        elif record["recovered"]:
            record["verdict_reason"] = "turn completed with valid output: recovered"
        elif job is None or state not in ("completed", "failed",
                                          "interrupted", "usage_limited"):
            record["verdict_reason"] = "timeout within 60 s: NOT recovered"
        else:
            record["verdict_reason"] = (
                f"terminal state={state} turn_status={turn_status} "
                f"valid_output={valid_output}: NOT recovered")
    finally:
        residue = stack.teardown()
        record["teardown"] = residue
        record["finished_at"] = time.time()
    out_path = os.path.join(run_root, "probe-record.json")
    with open(out_path, "w") as f:
        json.dump(record, f, ensure_ascii=False, indent=1, default=str)
    print(json.dumps({"recovered": record["recovered"],
                      "verdict_reason": record["verdict_reason"],
                      "state": record.get("state"),
                      "turn_status": record.get("turn_status"),
                      "valid_output": record.get("valid_output"),
                      "record": out_path}, ensure_ascii=False))


if __name__ == "__main__":
    main()

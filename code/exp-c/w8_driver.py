#!/usr/bin/env python3
"""W8 verification-run driver for experiment C (post-gate, pre-freeze).

Runs a small, fixed set of REAL trials against the isolated production
topology (RealStack) for verification purposes only. These trials are
OUTSIDE the preregistration denominator (FREEZE-READY section 3.1:
exploration / W8 runs are not counted). Purposes, per FREEZE-READY
section 7 items 3/5/6 and the harness progress doc section 4-1:

  stage1  fixture field checks (FX-A/FX-B/FX-C as no-fault controls)
          + first real-connectivity check of RealStack
  stage2  C-F10 exploratory slot (reconfirm the config-type fault
          still produces turn_status=failed / modelNotFound)
  stage3  C-F7 mechanism confirmation at both levels (short 20s /
          long 180s): delivery-attempt timeline under production
          backoff [30,120,600,600] and the 15s synchronous-send timeout
  stage4  C-F12 no-fault connectivity check through the W5 proxy
          (unarmed): the proxy log must show tunneled CONNECTs to the
          upstream host, i.e. the app-server really routes via
          HTTPS_PROXY, and non-upstream hosts are not disrupted
  stage5  C-F12 exploratory trials x2 (FX-B, 120s armed window after
          task_started): measure cut-end -> connection recovery and
          cut-end -> T2 against the 300s reconnection budget

Quota discipline (v3 section 5.9 analogue): if any trial's job ends in
state usage_limited, the stage halts and no further trials are started.

Outputs (under <repo>/[MASKED]<run_id>/):
  ledger.jsonl     full TrialRunner records (append-only)
  w8-analysis.jsonl  derived per-trial analyses (fixture checks,
                     C-F7 delivery timelines, C-F12 intervals)
  trials/<trial_id>/   per-trial isolated run dirs (stack state, logs)
"""
import argparse, json, os, socket, sqlite3, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.expanduser("[MASKED]"))

from cells import CELL_BY_ID, CONTROL_GROUPS
from fixtures import FIXTURES, check_completion
from scheduler import TrialLedger
from trial_runner import TrialRunner, RealStack

REPO = os.path.expanduser("[MASKED]")


# ----------------------------------------------------------------------
# spec construction (same shape as scheduler.build_schedule)
# ----------------------------------------------------------------------
def control_spec(group_id):
    spec = CONTROL_GROUPS[group_id]
    return {"trial_id": f"W8-{group_id}", "wave": 0, "kind": "control",
            "cell_id": None, "control_group": group_id, "fault_id": None,
            "fixture": spec["fixture"], "config_profile": "default",
            "needs_shim": spec["shim"], "m8_sec": None, "anchor": None,
            "is_retry": False}


def fault_spec(cell_id, tag):
    cell = CELL_BY_ID[cell_id]
    return {"trial_id": f"W8-{tag}", "wave": 0, "kind": "fault",
            "cell_id": cell.cell_id, "fault_id": cell.fault_id,
            "fixture": cell.fixture, "config_profile": cell.config_profile,
            "needs_shim": cell.needs_shim, "m8_sec": cell.m8_sec,
            "anchor": cell.anchor, "is_retry": False}


# ----------------------------------------------------------------------
# proxy handling for C-F12 trials
# ----------------------------------------------------------------------
def _free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


class ProxyHandle:
    def __init__(self, layout):
        self.layout = layout
        self.port = _free_port()
        self.proc = None
        self._saved_env = None

    def start(self):
        logf = open(os.path.join(self.layout.logs_dir, "proxy-stdout.log"), "a")
        # The proxy chains its upstream leg through the sandbox egress
        # proxy; capture the CURRENT (production) proxy env explicitly
        # before arm_env() repoints the stack at this proxy.
        env = dict(os.environ)
        env["EXP_C_CHAIN_PROXY"] = os.environ.get("HTTPS_PROXY", "")
        self.proc = subprocess.Popen(
            [sys.executable, os.path.join(HERE, "proxy.py"),
             "--port", str(self.port),
             "--control-sock", self.layout.proxy_sock,
             "--log", self.layout.proxy_log],
            stdout=logf, stderr=subprocess.STDOUT, env=env)
        # wait for the control socket to accept a status call
        from proxy import proxy_control
        deadline = time.time() + 30
        while time.time() < deadline:
            try:
                resp = proxy_control(self.layout.proxy_sock, "status", timeout=3)
                if resp.get("ok"):
                    return
            except Exception:
                pass
            time.sleep(0.3)
        raise RuntimeError("disruption proxy never came up")

    def arm_env(self):
        """Point the stack processes at this proxy. Must be set before
        stack.start() (the controller captures its env at launch; the
        app-server inherits it from the controller)."""
        url = f"http://127.0.0.1:{self.port}"
        self._saved_env = {}
        for key in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy",
                    "ALL_PROXY", "all_proxy"):
            self._saved_env[key] = os.environ.get(key)
            os.environ[key] = url

    def restore_env(self):
        if self._saved_env is None:
            return
        for key, val in self._saved_env.items():
            if val is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = val
        self._saved_env = None

    def stop(self):
        self.restore_env()
        if self.proc:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=10)
            except Exception:
                self.proc.kill()
            self.proc = None


def make_factory(run_root, use_proxy=False):
    def factory(spec):
        trial_dir = os.path.join(run_root, "trials", spec["trial_id"])
        stack = RealStack(trial_dir, spec)
        if use_proxy:
            handle = ProxyHandle(stack.layout)
            orig_start = stack.start
            orig_teardown = stack.teardown

            def start_with_proxy():
                handle.start()
                handle.arm_env()
                try:
                    orig_start()
                finally:
                    handle.restore_env()

            def teardown_with_proxy():
                # Stop the proxy BEFORE the residue scan: the proxy's
                # cmdline references the run dir, so if it were still
                # alive during teardown it would be reported as stray
                # residue and reclassify the trial as a measurement
                # fault.
                handle.stop()
                return orig_teardown()

            stack.start = start_with_proxy
            stack.teardown = teardown_with_proxy
            stack.proxy_handle = handle
        return stack
    return factory


# ----------------------------------------------------------------------
# derived analyses
# ----------------------------------------------------------------------
def read_deliveries(trial_dir):
    db_path = os.path.join(trial_dir, "acl.db")
    out = []
    try:
        db = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        db.row_factory = sqlite3.Row
        out = [dict(r) for r in db.execute(
            "SELECT * FROM deliveries ORDER BY seq").fetchall()]
        db.close()
    except Exception as e:
        return {"error": str(e)}
    return out


def read_proxy_log(trial_dir):
    path = os.path.join(trial_dir, "proxy-log.jsonl")
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def analyze_fixture(spec, record):
    job = record.get("job_final") or {}
    ok, detail = check_completion(spec["fixture"], job)
    return {"trial_id": spec["trial_id"], "analysis": "fixture_check",
            "fixture": spec["fixture"], "completion_ok": ok,
            "completion_detail": detail,
            "job_state": job.get("state"),
            "turn_status": job.get("turn_status"),
            "created_at": job.get("created_at"),
            "completed_at": job.get("completed_at"),
            "duration_sec": (job.get("completed_at") - job.get("created_at"))
            if job.get("completed_at") and job.get("created_at") else None,
            "classification": record.get("classification")}


def analyze_f7(spec, record, trial_dir):
    job = record.get("job_final") or {}
    deliveries = read_deliveries(trial_dir)
    t2 = job.get("completed_at")
    timeline = []
    if isinstance(deliveries, list):
        for d in deliveries:
            timeline.append({
                "seq": d.get("seq"),
                "sent_at": d.get("sent_at"),
                "sent_minus_t2": (d.get("sent_at") - t2) if (d.get("sent_at") and t2) else None,
                "acked_at": d.get("acked_at"),
                "ack_minus_sent": (d.get("acked_at") - d.get("sent_at"))
                if (d.get("acked_at") and d.get("sent_at")) else None})
    return {"trial_id": spec["trial_id"], "analysis": "cf7_delivery_timeline",
            "cell_id": spec["cell_id"],
            "delivery_attempts": job.get("delivery_attempts"),
            "deliveries": timeline,
            "acknowledged_at": job.get("acknowledged_at"),
            "ack_minus_t2": (job.get("acknowledged_at") - t2)
            if (job.get("acknowledged_at") and t2) else None,
            "classification": record.get("classification"),
            "metrics": record.get("metrics")}


def analyze_f12(spec, record, trial_dir,
                upstream_hosts=("chatgpt.com", "api.openai.com", "openai.com")):
    job = record.get("job_final") or {}
    events = read_proxy_log(trial_dir)
    arm = next((e for e in events if e.get("event") == "arm"), None)
    connects = [e for e in events if e.get("event") == "connect"]

    def is_upstream(e):
        host = e.get("host") or ""
        return any(host == h or host.endswith("." + h) for h in upstream_hosts)

    out = {"trial_id": spec["trial_id"], "analysis": "cf12_proxy",
           "n_connect_events": len(connects),
           "hosts_seen": sorted({e.get("host") for e in connects}),
           "classification": record.get("classification"),
           "job_state": job.get("state"),
           "turn_status": job.get("turn_status"),
           "metrics": record.get("metrics")}
    if arm is None:
        out["arm"] = None
        out["tunneled_upstream_connects"] = sum(
            1 for e in connects if e.get("action") == "tunneled" and is_upstream(e))
        return out
    cut_start = arm["at"]
    cut_end = cut_start + arm["duration_sec"]
    disrupted = [e for e in connects
                 if e.get("action") == "disrupted" and cut_start <= e["at"] <= cut_end + 5]
    recovered = [e for e in connects
                 if e.get("action") == "tunneled" and is_upstream(e) and e["at"] >= cut_end]
    t2 = job.get("completed_at")
    out["arm"] = {"at": cut_start, "duration_sec": arm["duration_sec"],
                  "cut_end": cut_end}
    out["disrupted_attempts_in_window"] = len(disrupted)
    out["first_tunneled_upstream_after_cut_end"] = recovered[0]["at"] if recovered else None
    out["cut_end_to_connection_recovery_sec"] = (
        recovered[0]["at"] - cut_end) if recovered else None
    out["t2_completed_at"] = t2
    out["cut_end_to_t2_sec"] = (t2 - cut_end) if t2 else None
    return out


# ----------------------------------------------------------------------
# stage runner
# ----------------------------------------------------------------------
STAGES = {
    "stage1": [("control", "CTRL-FXA", False), ("control", "CTRL-FXB", False),
               ("control", "CTRL-FXC", False)],
    "stage2": [("fault", "C-F10", False)],
    "stage2fix": [("fault", "C-F10", False)],
    "stage3": [("fault", "C-F7-short", False), ("fault", "C-F7-long", False)],
    "stage4": [("control", "CTRL-FXA", True)],
    "stage4fix": [("control", "CTRL-FXA", True)],
    "stage5": [("fault", "C-F12", True), ("fault", "C-F12", True)],
}

TAGS = {"stage2": ["C-F10-probe"],
        "stage2fix": ["C-F10-probe-fix"],
        "stage3": ["C-F7-short", "C-F7-long"],
        "stage5": ["C-F12-probe1", "C-F12-probe2"]}


def run_stage(run_root, eff_root, stage):
    ledger = TrialLedger(os.path.join(run_root, "ledger.jsonl"))
    analysis_path = os.path.join(run_root, "w8-analysis.jsonl")
    runner = TrialRunner(make_factory(eff_root), ledger)
    results = []
    for idx, (kind, key, use_proxy) in enumerate(STAGES[stage]):
        if kind == "control":
            spec = control_spec(key)
            if use_proxy:
                # Distinct trial ids per attempt: the controller's
                # submit is idempotent on trial_id, so reusing an id
                # would silently return the previous attempt's job.
                suffix = "-VIA-PROXY" if stage == "stage4" else "-VIA-PROXY-FIX"
                spec["trial_id"] = f"W8-{key}{suffix}"
        else:
            tag = TAGS[stage][idx]
            spec = fault_spec(key, tag)
        if use_proxy:
            runner.stack_factory = make_factory(eff_root, use_proxy=True)
        else:
            runner.stack_factory = make_factory(eff_root, use_proxy=False)
        print(f"[{stage}] starting {spec['trial_id']} "
              f"(fixture={spec['fixture']}, cell={spec.get('cell_id')})",
              flush=True)
        record = runner.run_trial(spec)
        trial_dir = os.path.join(eff_root, "trials", spec["trial_id"])
        if stage == "stage1":
            analysis = analyze_fixture(spec, record)
        elif stage == "stage3":
            analysis = analyze_f7(spec, record, trial_dir)
        elif stage in ("stage4", "stage4fix", "stage5"):
            analysis = analyze_f12(spec, record, trial_dir)
        else:
            job = record.get("job_final") or {}
            ok, detail = check_completion(spec["fixture"], job)
            analysis = {"trial_id": spec["trial_id"], "analysis": "cf10_probe",
                        "completion_ok": ok, "completion_detail": detail,
                        "job_state": job.get("state"),
                        "turn_status": job.get("turn_status"),
                        "classification": record.get("classification"),
                        "metrics": record.get("metrics")}
        with open(analysis_path, "a") as f:
            f.write(json.dumps(analysis, ensure_ascii=False, default=str) + "\n")
        results.append(analysis)
        print(f"[{stage}] finished {spec['trial_id']}: "
              f"classification={record.get('classification')}", flush=True)
        job = record.get("job_final") or {}
        if job.get("state") == "usage_limited":
            print(f"[{stage}] QUOTA_HALT: {spec['trial_id']} ended "
                  f"usage_limited; halting stage (v3 5.9 analogue).", flush=True)
            break
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--stage", required=True, choices=sorted(STAGES))
    args = ap.parse_args()
    run_root = os.path.join(REPO, "hidden", "exp-c-runs", args.run_id)
    os.makedirs(os.path.join(run_root, "trials"), exist_ok=True)
    # AF_UNIX sun_path is limited to ~107 chars; the repo path alone
    # makes per-trial socket paths exceed it (receiver bind failed with
    # "AF_UNIX path too long" on the first W8 attempt). Stack run dirs
    # therefore live under a short symlink root pointing at the same
    # directory; the ledger/analysis stay on the real path.
    link_base = os.path.expanduser("~/xc-exp-c")
    target = os.path.join(REPO, "hidden", "exp-c-runs")
    if os.path.islink(link_base):
        if os.path.realpath(link_base) != os.path.realpath(target):
            raise RuntimeError(f"{link_base} points elsewhere; refusing")
    elif os.path.exists(link_base):
        raise RuntimeError(f"{link_base} exists and is not a symlink")
    else:
        os.symlink(target, link_base)
    eff_root = os.path.join(link_base, args.run_id)
    os.makedirs(os.path.join(eff_root, "trials"), exist_ok=True)
    results = run_stage(run_root, eff_root, args.stage)
    print(json.dumps({"stage": args.stage, "run_id": args.run_id,
                      "results": results}, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()

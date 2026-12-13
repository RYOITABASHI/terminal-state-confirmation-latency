"""Trial runner: executes one scheduled trial against a stack and
records it in the ledger.

Stack interface (RealStack below for gated real runs; tests use fakes):
  start() / submit(prompt, key) -> job_id / ctl(req) / job(job_id)
  receiver_info(job_id) / real_terminal(job_id)
  notification_written(job_id) / natural_restart_detected()
  teardown() -> residue report

Flow per fault trial:
  build stack (config profile + shim per the cell) -> submit fixture ->
  arm/inject the fault (injectors wait for their own trigger condition;
  receiver-side ACK controls are armed immediately after submission,
  before any delivery can occur) -> observe until the job is terminal
  AND acked, or the M8 window from the anchor closes -> compute metrics
  -> classify (draft 0.4) -> teardown with residue verification (any
  residue reclassifies the trial as a measurement fault).

Real LLM execution is gated (J-C5): RealStack is provided for the
post-gate runs and is NOT exercised by the unit tests.
"""
import json, os, sqlite3, subprocess, sys, time

from cells import CELL_BY_ID
from fixtures import FIXTURES
from injectors import InjectContext, injector_for
from metrics import compute_trial_metrics, anchor_time
from scheduler import classify, MEASUREMENT_FAULT
from shim import read_shim_log

sys.path.insert(0, os.path.expanduser("[MASKED]"))


class TrialRunner:
    def __init__(self, stack_factory, ledger, clock=None, sleep=None,
                 poll_interval=1.0, control_timeout_sec=900):
        self.stack_factory = stack_factory
        self.ledger = ledger
        self.clock = clock or time.time
        self.sleep = sleep or time.sleep
        self.poll_interval = poll_interval
        self.control_timeout_sec = control_timeout_sec

    # ---------- observation ----------
    def _observe(self, stack, job_id, deadline):
        job = None
        while True:
            job = stack.job(job_id)
            if job and job.get("state") in ("completed", "failed", "interrupted",
                                            "usage_limited") \
                    and job.get("acknowledged_at") is not None:
                return job, True
            if self.clock() >= deadline:
                return job, False
            self.sleep(self.poll_interval)

    def _observe_control(self, stack, job_id):
        deadline = self.clock() + self.control_timeout_sec
        job, done = self._observe(stack, job_id, deadline)
        return job, done

    # ---------- main entry ----------
    def run_trial(self, spec):
        cell = CELL_BY_ID[spec["cell_id"]] if spec["kind"] == "fault" else None
        stack = self.stack_factory(spec)
        record = {"trial_id": spec["trial_id"], "wave": spec["wave"],
                  "kind": spec["kind"], "cell_id": spec.get("cell_id"),
                  "control_group": spec.get("control_group"),
                  "fixture": spec["fixture"], "is_retry": spec.get("is_retry", False),
                  "started_at": self.clock()}
        injection = None
        metrics = None
        observation_complete = True
        try:
            stack.start()
            if cell and cell.cell_id == "C-F10":
                injection = injector_for(cell.cell_id)(stack.ctx(), None)
            job_id = stack.submit(FIXTURES[spec["fixture"]]["prompt"],
                                  idempotency_key=spec["trial_id"])
            record["job_id"] = job_id
            if cell and cell.cell_id != "C-F10":
                injector = injector_for(cell.cell_id)
                if cell.cell_id in ("C-F11-i", "C-F11-ii"):
                    layout = getattr(stack, "layout", None)
                    reader = (lambda: read_shim_log(layout.shim_log)) if layout else None
                    injection = injector(stack.ctx(), job_id, shim_log_reader=reader)
                else:
                    injection = injector(stack.ctx(), job_id)
                if cell.needs_shim == "active":
                    self._resolve_shim_t_inject(stack, injection)
            record["injection"] = injection
            job = stack.job(job_id)
            done = False
            if cell:
                anchor = anchor_time(cell, job, injection or {})
                if anchor is None:
                    deadline = self.clock() + cell.m8_sec
                else:
                    deadline = anchor + cell.m8_sec
                job, done = self._observe(stack, job_id, deadline)
            else:
                job, done = self._observe_control(stack, job_id)
            record["job_final"] = job
            # "Observation complete" for classification means we hold a
            # final job record to judge. Reaching the M8 deadline without
            # recovery is a recovery FAILURE, not a measurement fault;
            # a measurement fault is when the record itself is missing.
            observation_complete = job is not None
            if cell:
                metrics = compute_trial_metrics(
                    cell, job, stack.receiver_info(job_id), injection or {},
                    stack.real_terminal(job_id),
                    human_interventions=record.get("human_interventions", 0),
                    notification_written=stack.notification_written(job_id))
            record["metrics"] = metrics
            if cell:
                record["classification"] = classify(
                    injection, metrics, observation_complete,
                    natural_restart=stack.natural_restart_detected())
            else:
                # Controls are not fault trials: they are the M4 baseline
                # and the apparatus sanity check, reported by completion.
                record["classification"] = ("control_completed" if done
                                            else "control_incomplete")
        finally:
            residue = stack.teardown()
            record["teardown"] = residue
            if residue and not residue.get("clean", True):
                record["classification"] = MEASUREMENT_FAULT
                record["teardown_residue"] = residue.get("residue")
            record["finished_at"] = self.clock()
            self.ledger.append(record)
        return record

    def _resolve_shim_t_inject(self, stack, injection):
        """For shim faults the effective t_inject is the instant the shim
        acted; resolve it from the shim's independent log."""
        layout = getattr(stack, "layout", None)
        if layout is None:
            return
        for rec in read_shim_log(layout.shim_log):
            if rec.get("action") in ("dropped", "duplicated", "held"):
                injection["t_inject"] = rec["at"]
                return


# ----------------------------------------------------------------------
# Real stack (gated; not exercised by unit tests)
# ----------------------------------------------------------------------
class RealStack:
    def __init__(self, run_dir, spec):
        from topology import RunLayout
        from version import write_manifest
        self.layout = RunLayout(run_dir)
        self.spec = spec
        cell = CELL_BY_ID[spec["cell_id"]] if spec["kind"] == "fault" else None
        profile = spec.get("config_profile", "default")
        use_shim = spec.get("needs_shim") in ("active", "passthrough")
        self.layout.build(config_profile=profile,
                          reconcile_period_sec=300, use_shim=use_shim)
        write_manifest(self.layout,
                       variant=("periodic-reconcile" if profile == "periodic-reconcile"
                                else "production"),
                       reconcile_period_sec=300)
        self._supervisor_proc = None
        self._ctx = None

    # -- lifecycle --
    def start(self):
        from topology import SubprocessLauncher
        launcher = SubprocessLauncher()
        launcher.ensure_receiver(self.layout)
        launcher.ensure_controller(self.layout)
        here = os.path.dirname(os.path.abspath(__file__))
        self._supervisor_proc = subprocess.Popen(
            [sys.executable, os.path.join(here, "supervisor_runner.py"),
             "--run-dir", self.layout.run_dir],
            stdout=open(os.path.join(self.layout.logs_dir, "supervisor.log"), "a"),
            stderr=subprocess.STDOUT)
        self._wait_control()

    def _wait_control(self):
        from acl.daemon import ctl
        deadline = time.time() + 120
        while time.time() < deadline:
            try:
                resp = ctl(self.layout.control_sock, {"cmd": "health"}, timeout=5)
                if "daemon_pid" in resp:
                    return
            except Exception:
                pass
            time.sleep(0.5)
        raise RuntimeError("controller control socket never came up")

    # -- interface --
    def ctl(self, req):
        from acl.daemon import ctl
        return ctl(self.layout.control_sock, req, timeout=60)

    def submit(self, prompt, idempotency_key=None):
        resp = self.ctl({"cmd": "submit", "prompt": prompt,
                         "idempotency_key": idempotency_key,
                         "submitted_by": "exp-c"})
        return resp["job_id"]

    def ctx(self):
        if self._ctx is None:
            self._ctx = InjectContext(self.layout, self.ctl)
        return self._ctx

    def job(self, job_id):
        from injectors import StoreReader
        try:
            return StoreReader(self.layout).job(job_id)
        except Exception:
            return None

    def receiver_info(self, job_id):
        info = {"saved": False, "processed_count": 0, "duplicate_deliveries": 0,
                "duplicate_job_rows": 0, "duplicate_executions": 0,
                "send_attempts": None}
        try:
            db = sqlite3.connect(f"file:{self.layout.receiver_db}?mode=ro", uri=True)
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT COUNT(*) c FROM inbox WHERE job_id=?",
                             (job_id,)).fetchone()
            info["saved"] = row["c"] > 0
            info["duplicate_deliveries"] = max(0, row["c"] - 1)
            info["processed_count"] = db.execute(
                "SELECT COUNT(*) c FROM processed_log WHERE job_id=?",
                (job_id,)).fetchone()["c"]
            db.close()
        except Exception:
            pass
        try:
            db = sqlite3.connect(f"file:{self.layout.db}?mode=ro", uri=True)
            info["send_attempts"] = db.execute(
                "SELECT delivery_attempts FROM jobs WHERE job_id=?",
                (job_id,)).fetchone()[0]
            db.close()
        except Exception:
            pass
        return info

    def real_terminal(self, job_id):
        """Independent channel: the shim tap log when the shim is in the
        path; otherwise the codex rollout for the job's thread. Returns
        None when neither yields a terminal status (metrics flag it)."""
        job = self.job(job_id)
        if not job:
            return None
        turn_id = job.get("turn_id")
        if os.path.exists(self.layout.shim_log):
            status = None
            for rec in read_shim_log(self.layout.shim_log):
                if rec.get("method") == "turn/completed":
                    status = "completed"  # refined below by payload scan
            # The shim log records method/id only; payload-level status is
            # taken from the rollout when available.
            if status is None:
                return None
        return RolloutReader().terminal_status(job.get("thread_id"), turn_id)

    def notification_written(self, job_id):
        try:
            db = sqlite3.connect(f"file:{self.layout.db}?mode=ro", uri=True)
            n = db.execute("SELECT COUNT(*) FROM notifications WHERE job_id=?",
                           (job_id,)).fetchone()[0]
            db.close()
            return n > 0
        except Exception:
            return False

    def natural_restart_detected(self):
        return False  # real-run detection is an operator-recorded input

    def teardown(self):
        from teardown import teardown as _teardown
        if self._supervisor_proc:
            self._supervisor_proc.terminate()
            try:
                self._supervisor_proc.wait(timeout=10)
            except Exception:
                self._supervisor_proc.kill()
        return _teardown(self.layout)


class RolloutReader:
    """Best-effort reader of codex rollout files (the execution side's
    own record, independent of the controller store). Returns the
    terminal status of a turn, or None."""

    def __init__(self, sessions_root=None):
        self.root = sessions_root or os.path.expanduser("~/.codex/sessions")

    def terminal_status(self, thread_id, turn_id):
        if not thread_id:
            return None
        path = None
        for dirpath, _dirs, files in os.walk(self.root):
            for name in files:
                if thread_id in name and name.endswith(".jsonl"):
                    path = os.path.join(dirpath, name)
                    break
            if path:
                break
        if not path:
            return None
        status = None
        try:
            with open(path) as f:
                for line in f:
                    try:
                        obj = json.loads(line)
                    except Exception:
                        continue
                    payload = obj.get("payload") or {}
                    if payload.get("turn_id") not in (turn_id, None):
                        continue
                    t = payload.get("type")
                    if t == "task_complete":
                        # A failed turn also ends in task_complete, with
                        # payload.error set (verified in the W8 C-F10
                        # probe rollout, 2026-12-12). Without this check
                        # every failed turn was misread as "completed"
                        # and the trial was falsely scored M7=1.
                        status = "failed" if payload.get("error") else "completed"
                    elif t == "turn_aborted":
                        status = "interrupted"
        except Exception:
            return None
        return status

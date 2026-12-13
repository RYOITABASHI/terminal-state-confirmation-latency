#!/usr/bin/env python3
"""Experiment-C main-run driver (fixed design implementation).

Implements protocol/experiment-c-driver-design-20261212.md sections
1-6 verbatim in form: segment start is idempotent, the schedule column
order is preserved, retries are appended only at the end of the final
wave, quota handling follows section 4 / v3 5.9 fixed values, T_cap is
18 h from the run-wide run_started_at, and driver-status.json /
run-manifest.json are pushed to the Mac mirror every 20 s.

The harness modules (scheduler / trial_runner / cells / metrics /
injectors / topology / ...) are used unmodified.

Completed set definition (per task contract, matching the post-run
runbook section 1.5 #2): a trial counts as completed iff its ledger
record carries a job_id. Records without a job_id are incomplete
submissions and stay in the remaining set.

Launch-day amendments (2026-12-12, documented in the run log
protocol/experiment-c-main-run-log-20261212.md): (1) the completed
set additionally requires a classification -- a record with a job_id
but no classification is an apparatus-failure record (the trial
runner raised before any judgement; nothing was measured), so the
trial stays in the remaining set and is re-measured in a fresh
stack; (2) C-F12 trials are wrapped with the W5 disruption proxy
handling proven in w8_driver.py (the unwrapped factory left
ctx.proxy_control pointing at a socket that never existed).
Neither amendment touches the harness modules, the schedule, or
any measurement condition.
"""
import argparse, json, os, shutil, socket, subprocess, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.expanduser("[MASKED]"))

from scheduler import build_schedule, plan_retries, TrialLedger, WAVES
from trial_runner import TrialRunner, RealStack

REPO = os.path.expanduser("[MASKED]")
RUNS_ROOT = os.path.join(REPO, "hidden", "exp-c-runs")

# Fixed values (design section 4 / 5)
T_CAP_SEC = 18 * 3600
PROBE_INTERVAL_SEC = 1800          # 30 min
PROBE_INTERVAL_FLAPPING_SEC = 7200  # 2 h after flapping
MAX_WAIT_PER_STOP_SEC = 86400      # 24 h per stop
MAX_CUMULATIVE_WAIT_SEC = 172800   # 48 h cumulative
STATUS_INTERVAL_SEC = 20

MAC_SSH_BASE = [
    "ssh", "-i", os.path.expanduser("~/.ssh/mac-mini-hayato"),
    "-o", "ProxyCommand=python3 " + os.path.expanduser(
        "[MASKED]") + " [MASKED] 22",
    "-o", "UserKnownHostsFile=" + os.path.expanduser(
        "[MASKED]"),
    "-o", "ConnectTimeout=15", "-o", "BatchMode=yes",
    "[MASKED]@[MASKED]",
]
MAC_MIRROR_CMD = ("mkdir -p expc-supervisor/mirror && "
                  "cat > expc-supervisor/mirror/status.json.tmp && "
                  "mv expc-supervisor/mirror/status.json.tmp "
                  "expc-supervisor/mirror/status.json")


# ----------------------------------------------------------------------
# Pure helpers (also used by the verification harness)
# ----------------------------------------------------------------------
def completed_trial_ids(records):
    """Completed set: trial_ids of records that reached a judged
    outcome (carry a classification). A record with a job_id but no
    classification is an apparatus-failure record (the trial runner
    raised before classification; nothing was measured), so the
    trial stays in the remaining set."""
    return {r["trial_id"] for r in records if r.get("classification")}


def read_ledger_records(ledger_path):
    if not os.path.exists(ledger_path):
        return []
    records = []
    with open(ledger_path) as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def compute_remaining(schedule, records):
    """Remaining trials in strict schedule order. Retries (plan_retries)
    are included only once every base trial is in the completed set,
    appended at the end of the final wave."""
    done = completed_trial_ids(records)
    base_remaining = [t for t in schedule if t["trial_id"] not in done]
    if base_remaining:
        return base_remaining, []
    retries = plan_retries(records, schedule)
    retry_remaining = [t for t in retries if t["trial_id"] not in done]
    return retry_remaining, retries


def wave_counts(trials):
    counts = {}
    for t in trials:
        counts[t["wave"]] = counts.get(t["wave"], 0) + 1
    return counts


def build_status(state, segment, driver_pid, records_count, now=None):
    return {
        "state": state,
        "segment": int(segment),
        "driver_pid": int(driver_pid),
        "updated_at": int(now if now is not None else time.time()),
        "records": int(records_count),
    }


def write_status_file(run_dir, status):
    """Write driver-status.json with separators=(',', ':') so the Mac
    supervisor's no-space grep contract holds, atomically."""
    os.makedirs(run_dir, exist_ok=True)
    path = os.path.join(run_dir, "driver-status.json")
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        f.write(json.dumps(status, separators=(",", ":")) + "\n")
    os.replace(tmp, path)
    return path


def write_driver_status(run_dir, state, segment, driver_pid,
                        records_count, now=None):
    """Small callable used by the driver loop and by verification."""
    return write_status_file(
        run_dir, build_status(state, segment, driver_pid,
                              records_count, now=now))


def atomic_write_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, default=str)
    os.replace(tmp, path)


def subject_identifier():
    """Subject version identifier via version.py's mechanism."""
    try:
        from version import subject_manifest
        m = subject_manifest("production")
        return {
            "agent_control_git_head": m.get("agent_control_git_head"),
            "subject_variant": m.get("subject_variant"),
            "variant_id": m.get("variant_id"),
            "acl_file_sha256": m.get("acl_file_sha256"),
            "harness_file_sha256": m.get("harness_file_sha256"),
        }
    except Exception as e:  # never let identification break the driver
        return {"error": str(e)}


# ----------------------------------------------------------------------
# Proxy handling for C-F12 trials (verbatim from w8_driver.py, where
# it was proven in the W8 verification runs; the C-F12 injector arms
# the disruption through the proxy control socket, and the stack's
# egress must route through the proxy from process launch).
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


def make_stack(eff_root, spec):
    """Stack factory for the main run. C-F12 trials get the proxy
    wrapper; every other trial uses the plain RealStack."""
    stack = RealStack(
        os.path.join(eff_root, "trials", spec["trial_id"]), spec)
    if spec.get("cell_id") == "C-F12":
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


# ----------------------------------------------------------------------
# Driver
# ----------------------------------------------------------------------
class MainRunDriver:
    def __init__(self, run_id, segment):
        self.run_id = run_id
        self.segment = int(segment)
        self.run_dir = os.path.join(RUNS_ROOT, run_id)
        self.ledger_path = os.path.join(self.run_dir, "ledger.jsonl")
        self.log_path = os.path.join(self.run_dir, "driver.log")
        self.manifest_path = os.path.join(self.run_dir, "run-manifest.json")
        self.quota_events_path = os.path.join(self.run_dir,
                                              "quota-events.jsonl")
        self.state = "running"
        self.abort_reason = None
        self.run_started_at = None
        self.t_cap_deadline = None
        self.segments = []
        self.manifest_events = []
        self.quota = {
            "stops": 0,
            "cumulative_wait_sec": 0,
            "flapping_consecutive": 0,
            "probe_interval_sec": PROBE_INTERVAL_SEC,
            "last_event": None,
        }
        self.subject = subject_identifier()
        self._stop_thread = threading.Event()
        self._thread = None
        self._lock = threading.Lock()
        self._first_trial_after_resume = False

    # ---------- logging / events ----------
    def log(self, msg):
        line = f"{time.time():.3f} {time.strftime('%Y-%m-%dT%H:%M:%S%z')} {msg}"
        try:
            with open(self.log_path, "a") as f:
                f.write(line + "\n")
        except Exception:
            pass
        print(line, flush=True)

    def quota_event(self, event, trial_id=None, reason=None, **extra):
        rec = {"at": time.time(), "event": event, "segment": self.segment,
               "trial_id": trial_id, "reason": reason}
        rec.update(extra)
        with open(self.quota_events_path, "a") as f:
            f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
        self.quota["last_event"] = rec
        self.manifest_events.append(rec)
        self.log(f"quota_event event={event} trial_id={trial_id} "
                 f"reason={reason}")
        self.write_manifest()
        return rec

    # ---------- status / manifest ----------
    def records_count(self):
        return len(read_ledger_records(self.ledger_path))

    def current_status(self):
        return build_status(self.state, self.segment, os.getpid(),
                            self.records_count())

    def write_status(self):
        return write_status_file(self.run_dir, self.current_status())

    def manifest_dict(self):
        return {
            "run_id": self.run_id,
            "state": self.state,
            "abort_reason": self.abort_reason,
            "run_started_at": self.run_started_at,
            "t_cap_deadline": self.t_cap_deadline,
            "segment": self.segment,
            "segments": self.segments,
            "records": self.records_count(),
            "quota": dict(self.quota),
            "subject": self.subject,
            "driver_pid": os.getpid(),
            "updated_at": time.time(),
            "events": self.manifest_events[-200:],
        }

    def write_manifest(self):
        with self._lock:
            atomic_write_json(self.manifest_path, self.manifest_dict())

    def push_status(self):
        try:
            with open(os.path.join(self.run_dir,
                                   "driver-status.json"), "rb") as f:
                data = f.read()
            proc = subprocess.run(MAC_SSH_BASE + [MAC_MIRROR_CMD],
                                  input=data, capture_output=True,
                                  timeout=40)
            if proc.returncode != 0:
                self.log("status_push_failed "
                         f"rc={proc.returncode} "
                         f"stderr={proc.stderr.decode(errors='replace')[:300]}")
        except Exception as e:
            self.log(f"status_push_failed error={e}")

    def _status_loop(self):
        while not self._stop_thread.is_set():
            try:
                self.write_status()
                self.write_manifest()
                self.push_status()
            except Exception as e:
                try:
                    self.log(f"status_loop_error error={e}")
                except Exception:
                    pass
            self._stop_thread.wait(STATUS_INTERVAL_SEC)

    def start_status_thread(self):
        self.write_status()
        self.write_manifest()
        self._thread = threading.Thread(target=self._status_loop,
                                        daemon=True)
        self._thread.start()

    def stop_status_thread(self):
        self._stop_thread.set()
        try:
            self.write_status()
            self.write_manifest()
        except Exception:
            pass

    # ---------- symlink / eff_root (same as w8b2_driver) ----------
    def setup_eff_root(self):
        os.makedirs(os.path.join(self.run_dir, "trials"), exist_ok=True)
        link_base = os.path.expanduser("~/xc-exp-c")
        target = os.path.join(REPO, "hidden", "exp-c-runs")
        if os.path.islink(link_base):
            if os.path.realpath(link_base) != os.path.realpath(target):
                raise RuntimeError(f"{link_base} points elsewhere; refusing")
        elif os.path.exists(link_base):
            raise RuntimeError(f"{link_base} exists and is not a symlink")
        else:
            os.symlink(target, link_base)
        eff_root = os.path.join(link_base, self.run_id)
        os.makedirs(os.path.join(eff_root, "trials"), exist_ok=True)
        return eff_root

    # ---------- quota probe ----------
    def run_probe(self):
        """Run quota_probe.py as a subprocess; judge by the affirmative
        definition recorded in probe-record.json (recovered is True).
        Returns (passed: bool, record_or_None, probe_run_id)."""
        # Keep the probe stack path short: the probe trial dir sits
        # under probes/<unique>/trials/<trial_id> and the harness
        # binds AF_UNIX sockets inside it (sun_path limit 107 chars).
        # The original seg<segment>-<epoch>-<pid> form pushed the
        # longest socket path past the limit and the probe stack
        # could never start (OSError: AF_UNIX path too long,
        # 2026-12-12 segment-1 launch). A short serial, seeded from
        # the on-disk probe dirs, stays unique across restarts.
        probes_root = os.path.join(self.run_dir, "probes")
        serial = 1
        if os.path.isdir(probes_root):
            serial = len(os.listdir(probes_root)) + 1
        unique = f"p{self.segment}-{serial}"
        probe_arg = f"{self.run_id}/probes/{unique}"
        probe_dir = os.path.join(self.run_dir, "probes", unique)
        os.makedirs(probe_dir, exist_ok=True)
        cmd = [sys.executable, os.path.join(HERE, "quota_probe.py"),
               probe_arg]
        self.log(f"quota_probe_start probe={probe_arg}")
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True,
                                  timeout=600)
            if proc.stdout:
                self.log(f"quota_probe_stdout {proc.stdout.strip()[:500]}")
            if proc.returncode != 0:
                self.log(f"quota_probe_nonzero rc={proc.returncode} "
                         f"stderr={(proc.stderr or '')[:500]}")
        except Exception as e:
            self.log(f"quota_probe_error error={e}")
            return False, None, probe_arg
        rec_path = os.path.join(probe_dir, "probe-record.json")
        if not os.path.exists(rec_path):
            # quota_probe writes under its own run_root, which is the
            # same directory; fall back to that exact path.
            rec_path = os.path.join(RUNS_ROOT, self.run_id, "probes",
                                    unique, "probe-record.json")
        if not os.path.exists(rec_path):
            self.log("quota_probe_no_record")
            return False, None, probe_arg
        try:
            with open(rec_path) as f:
                rec = json.load(f)
        except Exception as e:
            self.log(f"quota_probe_record_parse_error error={e}")
            return False, None, probe_arg
        passed = bool(rec.get("recovered") is True
                      and rec.get("turn_status") == "completed"
                      and rec.get("valid_output") is True)
        return passed, rec, probe_arg

    # ---------- quota wait (design section 4) ----------
    def quota_wait(self, trial_id, reason):
        """Wait, probing at the fixed interval, until recovery.
        Returns True to resume driving, False if the run is aborted."""
        self.quota["stops"] += 1
        stop_started = time.time()
        cumulative_base = self.quota["cumulative_wait_sec"]
        self.quota_event("quota_stop", trial_id=trial_id, reason=reason)
        while True:
            now = time.time()
            waited_this_stop = now - stop_started
            cumulative = cumulative_base + waited_this_stop
            self.quota["cumulative_wait_sec"] = cumulative
            if now >= self.t_cap_deadline:
                self.quota_event("quota_abort", trial_id=trial_id,
                                 reason="t_cap")
                self.state = "aborted"
                self.abort_reason = "t_cap"
                return False
            if waited_this_stop >= MAX_WAIT_PER_STOP_SEC or \
                    cumulative >= MAX_CUMULATIVE_WAIT_SEC:
                self.quota_event("quota_abort", trial_id=trial_id,
                                 reason="quota_wait_limit",
                                 waited_this_stop=waited_this_stop,
                                 cumulative_wait_sec=cumulative)
                self.state = "aborted"
                self.abort_reason = "quota_wait_limit"
                return False
            interval = self.quota["probe_interval_sec"]
            # Sleep in bounded chunks so T_cap / limits are honoured.
            deadline = min(now + interval, self.t_cap_deadline)
            while time.time() < deadline:
                time.sleep(min(5.0, max(0.0, deadline - time.time())))
            self.quota["cumulative_wait_sec"] = (
                cumulative_base + (time.time() - stop_started))
            passed, rec, probe_arg = self.run_probe()
            self.quota_event(
                "quota_probe_passed" if passed else "quota_probe_failed",
                trial_id=trial_id,
                reason=(rec or {}).get("verdict_reason"),
                probe=probe_arg)
            if passed:
                self.quota_event("quota_resumed", trial_id=trial_id,
                                 reason="probe_passed")
                self._first_trial_after_resume = True
                return True

    # ---------- manifest load / segment start ----------
    def load_prior_manifest(self):
        if not os.path.exists(self.manifest_path):
            return None
        try:
            with open(self.manifest_path) as f:
                return json.load(f)
        except Exception:
            return None

    def prepare_run_started_at(self, prior):
        if prior and prior.get("run_started_at"):
            self.run_started_at = float(prior["run_started_at"])
            self.segments = list(prior.get("segments") or [])
            self.manifest_events = list(prior.get("events") or [])
            q = prior.get("quota") or {}
            for k in self.quota:
                if k in q:
                    self.quota[k] = q[k]
        else:
            # Segment 1 fixes run_started_at for the whole run.
            self.run_started_at = time.time()
        self.t_cap_deadline = self.run_started_at + T_CAP_SEC

    def preserve_prior_manifest(self):
        if self.segment > 1 and os.path.exists(self.manifest_path):
            dest = os.path.join(
                self.run_dir,
                f"run-manifest-segment{self.segment - 1}.json")
            shutil.copyfile(self.manifest_path, dest)

    # ---------- main ----------
    def run(self):
        eff_root = self.setup_eff_root()
        ledger = TrialLedger(self.ledger_path)
        schedule = build_schedule()

        prior = self.load_prior_manifest()
        self.prepare_run_started_at(prior)
        self.preserve_prior_manifest()

        # Segment start (idempotent): (1) completed set, (2) remaining.
        records = ledger.records()
        remaining, _retries = compute_remaining(schedule, records)
        completed_at_start = len(completed_trial_ids(records))
        self.log(f"segment_start segment={self.segment} "
                 f"completed={completed_at_start} "
                 f"remaining={len(remaining)} "
                 f"run_started_at={self.run_started_at} "
                 f"t_cap_deadline={self.t_cap_deadline}")

        self.start_status_thread()
        try:
            if not remaining:
                self.state = "completed"
                self._record_resumed(completed_at_start)
                self.log("run_completed no_remaining")
                return 0

            # (3) Pre-probe. Failure enters the quota-wait procedure
            # without submitting any trial.
            passed, rec, probe_arg = self.run_probe()
            self.quota_event(
                "segment_probe_passed" if passed else "segment_probe_failed",
                trial_id=None,
                reason=(rec or {}).get("verdict_reason"), probe=probe_arg)
            if not passed:
                if not self.quota_wait(None, "segment_probe_failed"):
                    return 0
            else:
                self._first_trial_after_resume = True

            # (4) run_resumed in the manifest.
            self._record_resumed(completed_at_start)

            # (5) Drive from the head of the remaining column.
            def factory(spec):
                return make_stack(eff_root, spec)

            runner = TrialRunner(factory, ledger)
            last_wave = None
            while True:
                records = ledger.records()
                remaining, _r = compute_remaining(schedule, records)
                if not remaining:
                    self.state = "completed"
                    self.log("run_completed all_trials_done")
                    return 0
                spec = remaining[0]
                if spec["wave"] != last_wave:
                    # Starting a new wave: T_cap check first.
                    if time.time() >= self.t_cap_deadline:
                        self.state = "aborted"
                        self.abort_reason = "t_cap"
                        self.quota_event("run_aborted", trial_id=None,
                                         reason="t_cap")
                        self.log("run_aborted reason=t_cap "
                                 f"next_wave={spec['wave']}")
                        return 0
                    last_wave = spec["wave"]
                trial_id = spec["trial_id"]
                self.log(f"trial_start trial_id={trial_id} "
                         f"wave={spec['wave']}")
                try:
                    record = runner.run_trial(spec)
                except Exception as e:
                    # TrialRunner appends to the ledger in its finally;
                    # an exception reaching here means a stack /
                    # infrastructure failure, not an ordinary trial
                    # outcome. Stop as driver_error (no auto-restart).
                    self.log(f"trial_exception trial_id={trial_id} "
                             f"error={e!r}")
                    self.state = "driver_error"
                    self.abort_reason = f"run_trial_exception: {e}"
                    self.quota_event("driver_error", trial_id=trial_id,
                                     reason=str(e))
                    return 1
                classification = record.get("classification")
                self.log(f"trial_end trial_id={trial_id} "
                         f"classification={classification}")
                # Quota signal detection (immediately after the trial).
                job_final = record.get("job_final") or {}
                usage_limited = job_final.get("state") == "usage_limited"
                missing_job_id = not record.get("job_id")
                if usage_limited or missing_job_id:
                    reason = ("usage_limited" if usage_limited
                              else "submission_level_rejection_no_job_id")
                    was_first_after_resume = \
                        self._first_trial_after_resume
                    self._first_trial_after_resume = False
                    if usage_limited and was_first_after_resume:
                        # Flapping: first trial after a resume ended
                        # usage_limited again.
                        self.quota["flapping_consecutive"] += 1
                        self.quota["probe_interval_sec"] = \
                            PROBE_INTERVAL_FLAPPING_SEC
                        self.quota_event(
                            "quota_flapping", trial_id=trial_id,
                            reason=reason,
                            flapping_consecutive=self.quota[
                                "flapping_consecutive"],
                            next_probe_interval_sec=self.quota[
                                "probe_interval_sec"])
                        if self.quota["flapping_consecutive"] >= 2:
                            self.quota_event(
                                "quota_abort", trial_id=trial_id,
                                reason="quota_circuit_breaker")
                            self.state = "aborted"
                            self.abort_reason = "quota_circuit_breaker"
                            self.log("run_aborted "
                                     "reason=quota_circuit_breaker")
                            return 0
                    if not self.quota_wait(trial_id, reason):
                        return 0
                    # After a successful wait, the resumed wave is
                    # not a new wave for T_cap purposes.
                    continue
                # A normally classified trial breaks any flapping run
                # and restores the base probe interval.
                if self._first_trial_after_resume:
                    self._first_trial_after_resume = False
                    self.quota["flapping_consecutive"] = 0
                    self.quota["probe_interval_sec"] = PROBE_INTERVAL_SEC
        finally:
            self.stop_status_thread()

    def _record_resumed(self, completed_at_start):
        seg_rec = {
            "segment": self.segment,
            "started_at": time.time(),
            "driver_pid": os.getpid(),
            "completed_at_start": completed_at_start,
            "event": "run_resumed",
        }
        self.segments.append(seg_rec)
        self.manifest_events.append(
            {"at": seg_rec["started_at"], "event": "run_resumed",
             "segment": self.segment, "driver_pid": os.getpid(),
             "completed_at_start": completed_at_start})
        self.write_manifest()
        self.log(f"run_resumed segment={self.segment} "
                 f"completed_at_start={completed_at_start}")


# ----------------------------------------------------------------------
def dry_schedule(run_id):
    schedule = build_schedule()
    ledger_path = os.path.join(RUNS_ROOT, run_id, "ledger.jsonl")
    records = read_ledger_records(ledger_path)
    remaining, retries_all = compute_remaining(schedule, records)
    # plan_retries is only meaningful once the base column is complete;
    # report the retry count that would currently be appended (0 while
    # base trials remain).
    result = {
        "run_id": run_id,
        "dry_schedule": True,
        "total_schedule": len(schedule),
        "completed": len(completed_trial_ids(records)),
        "remaining": len(remaining),
        "wave_counts": {str(k): v for k, v in
                        sorted(wave_counts(schedule).items())},
        "remaining_wave_counts": {str(k): v for k, v in
                                  sorted(wave_counts(remaining).items())},
        "waves": WAVES,
        "trials_per_wave": len(schedule) // WAVES if WAVES else 0,
        "retries": len(retries_all) if not [
            t for t in schedule
            if t["trial_id"] not in completed_trial_ids(records)] else 0,
        "remaining_trial_ids": [t["trial_id"] for t in remaining],
    }
    print(json.dumps(result, ensure_ascii=False))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--segment", required=True, type=int)
    ap.add_argument("--dry-schedule", action="store_true")
    args = ap.parse_args(argv)
    if args.dry_schedule:
        return dry_schedule(args.run_id)
    driver = MainRunDriver(args.run_id, args.segment)
    try:
        return driver.run()
    except Exception as e:
        # Unrecoverable driver error: record it in both status and
        # manifest so the supervisor does NOT auto-restart.
        driver.state = "driver_error"
        driver.abort_reason = f"driver_exception: {e}"
        try:
            os.makedirs(driver.run_dir, exist_ok=True)
            driver.log(f"driver_error error={e!r}")
            driver.write_status()
            if driver.run_started_at is None:
                driver.run_started_at = time.time()
                driver.t_cap_deadline = driver.run_started_at + T_CAP_SEC
            driver.write_manifest()
        except Exception:
            pass
        return 1


if __name__ == "__main__":
    sys.exit(main())

"""W1: production-topology isolated harness.

Builds a per-trial / per-run directory containing everything the real ACL
stack needs, with every path, socket and DB redirected into that
directory:

    <run_dir>/
      config.json            controller config (production parameters)
      acl.db                 controller store
      receiver.db            receiver store
      control.sock           controller control socket
      receiver.sock          receiver socket
      controller.json        controller heartbeat (supervisor target)
      receiver.json          receiver heartbeat (supervisor target)
      acl-supervisor.json    supervisor's own status
      daemon-status.json     controller daemon status (appserver_pid)
      controller.lock / receiver.lock / supervisor.lock
      bin/ensure_controller.sh / ensure_receiver.sh   (idempotent launchers)
      logs/                  stdout/stderr of launched processes
      version.json           subject + harness version manifest

Production parameters (preregistration draft 0.1): delivery_backoff
[30, 120, 600, 600], supervisor interval 15s / staleness 45s,
approval_dwell 300s, loop_interval 0.3s. The harness NEVER shortens the
backoff. safe_state_path points inside the run dir so a production
STOP-ALL state can neither leak in nor be affected.

The supervisor is the real acl.supervisor module; supervisor_runner.py
overrides its STATE/TARGETS to the run dir and calls its main().
"""
import json, os, stat, subprocess, sys

AGENT_CONTROL = os.path.expanduser("[MASKED]")
PRODUCTION_STATE = os.path.expanduser("~/.local/state/agent-control")
EXP_C_DIR = os.path.dirname(os.path.abspath(__file__))

PRODUCTION_BACKOFF = [30, 120, 600, 600]
SUPERVISOR_INTERVAL_SEC = 15
SUPERVISOR_STALE_AFTER_SEC = 45


class IsolationError(RuntimeError):
    pass


def _assert_isolated(run_dir):
    rd = os.path.realpath(run_dir)
    forbidden = [os.path.realpath(PRODUCTION_STATE), os.path.realpath(AGENT_CONTROL)]
    for f in forbidden:
        if rd == f or rd.startswith(f + os.sep):
            raise IsolationError(f"run_dir {rd} is inside forbidden path {f}")
    if "experiment-b" in rd:
        raise IsolationError(f"run_dir {rd} touches an experiment-B directory")


class RunLayout:
    def __init__(self, run_dir):
        _assert_isolated(run_dir)
        self.run_dir = os.path.abspath(run_dir)
        self.bin_dir = os.path.join(self.run_dir, "bin")
        self.logs_dir = os.path.join(self.run_dir, "logs")
        self.config = os.path.join(self.run_dir, "config.json")
        self.db = os.path.join(self.run_dir, "acl.db")
        self.receiver_db = os.path.join(self.run_dir, "receiver.db")
        self.control_sock = os.path.join(self.run_dir, "control.sock")
        self.receiver_sock = os.path.join(self.run_dir, "receiver.sock")
        self.controller_hb = os.path.join(self.run_dir, "controller.json")
        self.receiver_hb = os.path.join(self.run_dir, "receiver.json")
        self.supervisor_status = os.path.join(self.run_dir, "acl-supervisor.json")
        self.daemon_status = os.path.join(self.run_dir, "daemon-status.json")
        self.controller_lock = os.path.join(self.run_dir, "controller.lock")
        self.receiver_lock = os.path.join(self.run_dir, "receiver.lock")
        self.safe_state = os.path.join(self.run_dir, "safe.json")
        self.version_file = os.path.join(self.run_dir, "version.json")
        self.shim_sock = os.path.join(self.run_dir, "shim-control.sock")
        self.shim_log = os.path.join(self.run_dir, "shim-log.jsonl")
        self.proxy_sock = os.path.join(self.run_dir, "proxy-control.sock")
        self.proxy_log = os.path.join(self.run_dir, "proxy-log.jsonl")

    # ---------- construction ----------
    def build(self, config_profile="default", reconcile_period_sec=None,
              use_shim=False):
        os.makedirs(self.bin_dir, exist_ok=True)
        os.makedirs(self.logs_dir, exist_ok=True)
        cfg = {
            "approval_dwell_sec": 300,
            "delivery_backoff": list(PRODUCTION_BACKOFF),
            "loop_interval": 0.3,
            "safe_state_path": self.safe_state,
            "extra_codex_args": [],
        }
        if config_profile == "fxd-model-not-found":
            from fixtures import FX_D_MODEL_OVERRIDE
            cfg["extra_codex_args"] = ["-c", f'model="{FX_D_MODEL_OVERRIDE}"']
        elif config_profile not in ("default", "periodic-reconcile"):
            raise ValueError(f"unknown config profile {config_profile}")
        with open(self.config, "w") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=1, sort_keys=True)
        with open(self.safe_state, "w") as f:
            json.dump({"stop_all": False}, f)
        self._write_ensure_scripts(config_profile, reconcile_period_sec, use_shim)
        return self

    def _controller_cmd(self, config_profile, reconcile_period_sec, use_shim):
        """Launch command for the controller. The exp-c controller_runner
        runs the real acl.daemon.Daemon; it deviates from a plain
        `python3 -m acl.daemon` launch only when the trial arms the shim
        (codex binary path redirected to the shim launcher) or selects
        the periodic-reconcile variant (W6)."""
        py = sys.executable or "python3"
        cmd = [py, os.path.join(EXP_C_DIR, "controller_runner.py")]
        if config_profile == "periodic-reconcile":
            cmd += ["--variant", "periodic-reconcile",
                    "--reconcile-period", str(reconcile_period_sec or 300)]
        if use_shim:
            cmd += ["--shim-control-sock", self.shim_sock,
                    "--shim-log", self.shim_log]
        return cmd

    def _write_ensure_scripts(self, config_profile, reconcile_period_sec, use_shim):
        ctrl_cmd = self._controller_cmd(config_profile, reconcile_period_sec, use_shim)
        ctrl_line = " ".join(ctrl_cmd + [
            "--db", self.db, "--control-sock", self.control_sock,
            "--receiver-sock", self.receiver_sock,
            "--status", self.daemon_status, "--config", self.config,
            "--heartbeat", self.controller_hb, "--lock", self.controller_lock])
        ensure_ctrl = f"""#!/bin/bash
# Idempotent launcher for the experiment-C controller (isolated run dir).
# Mirrors production bin/ensure_acl.sh in form; all paths are run-local.
set -u
if pgrep -f "exp-c.*{self.db}" >/dev/null 2>&1; then exit 0; fi
cd "{AGENT_CONTROL}"
nohup {ctrl_line} >>"{self.logs_dir}/controller.log" 2>&1 &
exit 0
"""
        recv_line = " ".join([sys.executable or "python3", "-m", "acl.receiver_daemon",
                              "--sock", self.receiver_sock, "--db", self.receiver_db,
                              "--status", self.receiver_hb, "--lock", self.receiver_lock])
        ensure_recv = f"""#!/bin/bash
# Idempotent launcher for the experiment-C receiver (separate process,
# exactly the production module; run-local paths only).
set -u
if pgrep -f "acl[.]receiver_daemon.*{self.receiver_sock}" >/dev/null 2>&1; then exit 0; fi
cd "{AGENT_CONTROL}"
nohup {recv_line} >>"{self.logs_dir}/receiver.log" 2>&1 &
exit 0
"""
        for name, body in (("ensure_controller.sh", ensure_ctrl),
                           ("ensure_receiver.sh", ensure_recv)):
            path = os.path.join(self.bin_dir, name)
            with open(path, "w") as f:
                f.write(body)
            os.chmod(path, os.stat(path).st_mode | stat.S_IEXEC)

    # ---------- supervisor targets (consumed by supervisor_runner) ----------
    def supervisor_targets(self):
        return [
            {"name": "acl-controller", "status": self.controller_hb,
             "ensure": os.path.join(self.bin_dir, "ensure_controller.sh"),
             "proc_match": "controller_runner"},
            {"name": "acl-receiver", "status": self.receiver_hb,
             "ensure": os.path.join(self.bin_dir, "ensure_receiver.sh"),
             "proc_match": "acl.receiver_daemon"},
        ]


class SubprocessLauncher:
    """Real launcher: runs the generated ensure scripts (which nohup the
    daemons). Used only in gated real runs; unit tests use FakeLauncher."""

    def ensure_controller(self, layout):
        subprocess.run(["bash", os.path.join(layout.bin_dir, "ensure_controller.sh")],
                       capture_output=True, timeout=30)

    def ensure_receiver(self, layout):
        subprocess.run(["bash", os.path.join(layout.bin_dir, "ensure_receiver.sh")],
                       capture_output=True, timeout=30)


class FakeLauncher:
    """Records ensure calls without starting anything (tests)."""

    def __init__(self):
        self.calls = []

    def ensure_controller(self, layout):
        self.calls.append(("controller", layout.run_dir))

    def ensure_receiver(self, layout):
        self.calls.append(("receiver", layout.run_dir))

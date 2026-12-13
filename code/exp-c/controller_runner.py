#!/usr/bin/env python3
"""Experiment-C controller entrypoint.

Runs the REAL acl.daemon.Daemon (unmodified). Two harness-side seams,
both applied by monkeypatching module attributes in this process only -
no production file is changed:

  --shim-control-sock/--shim-log : redirect acl.appserver.CODEX to the
      exp-c shim launcher, so the notification shim process sits on the
      app-server stdio path (W2). The real codex path is passed to the
      launcher via the EXP_C_REAL_CODEX environment variable.
  --variant periodic-reconcile   : substitute the W6 variant controller
      class (variant_periodic.PeriodicReconcileController) for
      acl.daemon.Controller.

With neither option, behavior is identical to `python3 -m acl.daemon`.
"""
import argparse, fcntl, os, sys, threading

sys.path.insert(0, os.path.expanduser("[MASKED]"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import acl.appserver
import acl.daemon


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--control-sock", required=True)
    ap.add_argument("--receiver-sock", required=True)
    ap.add_argument("--receiver-db", default=None)
    # acl.daemon.Daemon reads args.with_receiver unconditionally. The
    # exp-c topology runs the receiver as a separate process, so this
    # stays False here; the flag exists only to satisfy the Daemon's
    # expected namespace (found by the W8 verification run, 2026-12-12).
    ap.add_argument("--with-receiver", action="store_true")
    ap.add_argument("--status", required=True)
    ap.add_argument("--config", default=None)
    ap.add_argument("--heartbeat", default=None)
    ap.add_argument("--lock", default=None)
    ap.add_argument("--variant", choices=["none", "periodic-reconcile"], default="none")
    ap.add_argument("--reconcile-period", type=int, default=300)
    ap.add_argument("--shim-control-sock", default=None)
    ap.add_argument("--shim-log", default=None)
    args = ap.parse_args()

    if args.shim_control_sock:
        real_codex = acl.appserver.CODEX
        os.environ["EXP_C_REAL_CODEX"] = real_codex
        os.environ["EXP_C_SHIM_CONTROL_SOCK"] = args.shim_control_sock
        os.environ["EXP_C_SHIM_LOG"] = args.shim_log or ""
        acl.appserver.CODEX = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "shim_launcher.py")

    if args.variant == "periodic-reconcile":
        from variant_periodic import PeriodicReconcileController
        run_dir = os.path.dirname(os.path.abspath(args.db))
        cycle_log = os.path.join(run_dir, "reconcile-cycles.jsonl")
        period = args.reconcile_period

        def _factory(store, receiver_sock, config=None):
            return PeriodicReconcileController(
                store, receiver_sock, config,
                reconcile_period_sec=period, cycle_log_path=cycle_log)
        acl.daemon.Controller = _factory

    if args.lock:
        os.makedirs(os.path.dirname(args.lock), exist_ok=True)
        lockf = open(args.lock, "w")
        try:
            fcntl.flock(lockf, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            print("exp-c controller already running; exiting", flush=True)
            return

    daemon = acl.daemon.Daemon(args)
    if args.heartbeat:
        threading.Thread(target=acl.daemon.heartbeat_loop, args=(args, daemon),
                         daemon=True).start()
    daemon.run()


if __name__ == "__main__":
    main()

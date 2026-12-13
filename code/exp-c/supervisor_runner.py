#!/usr/bin/env python3
"""Experiment-C supervisor entrypoint.

Runs the REAL acl.supervisor module (unmodified production code) with
its module-level STATE and TARGETS redirected to the isolated run dir:
heartbeat files, status file, lock file and the ensure scripts it calls
are all run-local. Supervision semantics (interval 15s, staleness 45s,
pid-alive + heartbeat-fresh check, restart via idempotent launchers)
are exactly the production ones.
"""
import argparse, os, sys

sys.path.insert(0, os.path.expanduser("[MASKED]"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import acl.supervisor as sup
from topology import RunLayout, SUPERVISOR_INTERVAL_SEC, SUPERVISOR_STALE_AFTER_SEC


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--interval", type=int, default=SUPERVISOR_INTERVAL_SEC)
    ap.add_argument("--stale-after", type=int, default=SUPERVISOR_STALE_AFTER_SEC)
    ap.add_argument("--once", action="store_true")
    args = ap.parse_args()

    layout = RunLayout(args.run_dir)
    sup.STATE = layout.run_dir
    sup.TARGETS = layout.supervisor_targets()
    sys.argv = ["acl.supervisor", "--interval", str(args.interval),
                "--stale-after", str(args.stale_after)]
    if args.once:
        sys.argv.append("--once")
    sup.main()


if __name__ == "__main__":
    main()

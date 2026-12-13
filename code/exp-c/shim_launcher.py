#!/usr/bin/env python3
"""Shim launcher: the executable the adapter spawns in place of codex.

controller_runner.py sets acl.appserver.CODEX to this file and exports
EXP_C_REAL_CODEX / EXP_C_SHIM_CONTROL_SOCK / EXP_C_SHIM_LOG. The
launcher simply execs shim_process.py with the argv it received
(`app-server --stdio -c ...`), so the shim process replaces this one
and inherits the stdio contract exactly.
"""
import os, sys

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    os.execv(sys.executable,
             [sys.executable, os.path.join(here, "shim_process.py")] + sys.argv[1:])

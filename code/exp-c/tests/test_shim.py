"""Subprocess tests for the W2 shim: the real shim_process relays a fake
codex child (a stub script; no LLM anywhere)."""
import json, os, queue, subprocess, sys, tempfile, threading, time, unittest

import tests  # noqa: F401
from shim import shim_control, read_shim_log

EXP_C = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FAKE_CODEX = r'''
import sys
for line in sys.stdin:
    if "go" in line:
        for seq, method in ((1, "item/completed"), (2, "turn/completed"),
                            (3, "item/completed")):
            sys.stdout.write(json.dumps(
                {"method": method, "params": {"seq": seq}}) + "\n")
            sys.stdout.flush()
'''


class ShimProc:
    def __init__(self, tmp):
        self.tmp = tmp
        fake = os.path.join(tmp, "fake_codex.py")
        with open(fake, "w") as f:
            f.write("#!/usr/bin/env python3\nimport json\n" + FAKE_CODEX)
        os.chmod(fake, 0o755)
        self.sock = os.path.join(tmp, "shim.sock")
        self.log = os.path.join(tmp, "shim.jsonl")
        env = dict(os.environ, EXP_C_REAL_CODEX=fake,
                   EXP_C_SHIM_CONTROL_SOCK=self.sock, EXP_C_SHIM_LOG=self.log)
        self.proc = subprocess.Popen(
            [sys.executable, os.path.join(EXP_C, "shim_process.py"),
             "app-server", "--stdio"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            text=True, bufsize=1, env=env)
        self.lines = queue.Queue()
        threading.Thread(target=self._reader, daemon=True).start()
        for _ in range(100):
            if os.path.exists(self.sock):
                break
            time.sleep(0.05)

    def _reader(self):
        for line in self.proc.stdout:
            self.lines.put(line.strip())

    def go(self):
        self.proc.stdin.write("go\n")
        self.proc.stdin.flush()

    def collect(self, n, timeout=5):
        out = []
        deadline = time.time() + timeout
        while len(out) < n and time.time() < deadline:
            try:
                out.append(self.lines.get(timeout=max(0.1, deadline - time.time())))
            except queue.Empty:
                break
        return [json.loads(x) for x in out if x]

    def stop(self):
        try:
            self.proc.stdin.close()
        except Exception:
            pass
        self.proc.terminate()
        self.proc.wait(timeout=5)


class TestShim(unittest.TestCase):
    def setUp(self):
        self.shim = ShimProc(tempfile.mkdtemp())

    def tearDown(self):
        self.shim.stop()

    @staticmethod
    def seqs(objs):
        return [o["params"]["seq"] for o in objs]

    def test_passthrough(self):
        self.shim.go()
        objs = self.shim.collect(3)
        self.assertEqual(self.seqs(objs), [1, 2, 3])

    def test_drop_next_turn_completed(self):
        resp = shim_control(self.shim.sock, "drop_next", method="turn/completed")
        self.assertTrue(resp["ok"])
        self.shim.go()
        objs = self.shim.collect(2)
        self.assertEqual(self.seqs(objs), [1, 3])
        actions = [r["action"] for r in read_shim_log(self.shim.log)]
        self.assertIn("dropped", actions)

    def test_duplicate_next(self):
        shim_control(self.shim.sock, "duplicate_next", method="turn/completed")
        self.shim.go()
        objs = self.shim.collect(4)
        self.assertEqual(self.seqs(objs), [1, 2, 2, 3])

    def test_hold_until_releases_after_turn_completed(self):
        shim_control(self.shim.sock, "hold_until", methods=["item/completed"],
                     release_method="turn/completed")
        self.shim.go()
        objs = self.shim.collect(3)
        self.assertEqual(self.seqs(objs), [2, 1, 3])
        actions = [r["action"] for r in read_shim_log(self.shim.log)]
        self.assertIn("held", actions)
        self.assertIn("released", actions)


if __name__ == "__main__":
    unittest.main()

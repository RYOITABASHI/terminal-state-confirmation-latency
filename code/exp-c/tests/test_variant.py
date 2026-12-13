import json, os, tempfile, time, unittest

import tests  # noqa: F401
from acl.controller import Controller
from variant_periodic import PeriodicReconcileController


class StubStore:
    def __init__(self):
        self.jobs = []

    def list_jobs(self, state=None):
        return list(self.jobs)

    def event(self, *a, **k):
        pass

    def notify_human(self, *a, **k):
        pass


class TestVariant(unittest.TestCase):
    def test_is_production_controller_with_production_defaults(self):
        c = PeriodicReconcileController(StubStore(), "/tmp/none.sock", {},
                                        reconcile_period_sec=300)
        self.assertIsInstance(c, Controller)
        # production delivery backoff is the class default, unshortened
        self.assertEqual(c.cfg["delivery_backoff"], [30, 120, 600, 600])
        self.assertEqual(c.reconcile_period_sec, 300)

    def test_periodic_loop_invokes_reconcile_and_logs_cycles(self):
        log = os.path.join(tempfile.mkdtemp(), "cycles.jsonl")
        c = PeriodicReconcileController(StubStore(), "/tmp/none.sock", {},
                                        reconcile_period_sec=0.05,
                                        cycle_log_path=log)
        calls = []
        c.reconcile = lambda: calls.append(1)
        import threading
        th = threading.Thread(target=c._periodic_loop, daemon=True)
        th.start()
        time.sleep(0.22)
        c._periodic_stop.set()
        th.join(timeout=2)
        self.assertGreaterEqual(len(calls), 3)
        lines = [json.loads(x) for x in open(log)]
        self.assertGreaterEqual(len(lines), 3)
        self.assertEqual(lines[0]["period_sec"], 0.05)
        self.assertEqual(lines[0]["variant"],
                         "exp-c/periodic-reconcile/v1")


if __name__ == "__main__":
    unittest.main()

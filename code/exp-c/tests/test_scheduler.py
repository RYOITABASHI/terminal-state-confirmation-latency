import unittest

import tests  # noqa: F401
from cells import CELLS, CONTROL_GROUPS, total_slots
from scheduler import (build_schedule, plan_retries, classify, summarize,
                       TrialLedger, RECOVERED, RECOVERY_FAILED,
                       INJECTION_NOT_ESTABLISHED, MEASUREMENT_FAULT,
                       NATURAL_RESTART)
import tempfile, os


class TestScheduler(unittest.TestCase):
    def test_total_slots_120(self):
        self.assertEqual(len(CELLS), 19)
        self.assertEqual(len(CONTROL_GROUPS), 5)
        self.assertEqual(total_slots(), 120)

    def test_schedule_shape(self):
        sched = build_schedule()
        self.assertEqual(len(sched), 120)
        for wave in range(1, 6):
            wt = [t for t in sched if t["wave"] == wave]
            self.assertEqual(len(wt), 24)
            self.assertEqual(sum(1 for t in wt if t["kind"] == "fault"), 19)
            self.assertEqual(sum(1 for t in wt if t["kind"] == "control"), 5)

    def test_schedule_deterministic(self):
        self.assertEqual([t["trial_id"] for t in build_schedule()],
                         [t["trial_id"] for t in build_schedule()])

    def test_plan_retries_once_per_occurrence(self):
        sched = build_schedule()
        recs = [{"trial_id": "C-F2-w1", "classification": INJECTION_NOT_ESTABLISHED},
                {"trial_id": "C-F2-w1", "classification": INJECTION_NOT_ESTABLISHED},
                {"trial_id": "C-F3-w2", "classification": MEASUREMENT_FAULT},
                {"trial_id": "C-F5-w1", "classification": RECOVERED}]
        retries = plan_retries(recs, sched)
        self.assertEqual(len(retries), 2)
        self.assertTrue(all(r["is_retry"] for r in retries))

    def test_classify(self):
        ok_inj = {"established": True}
        bad_inj = {"established": False}
        self.assertEqual(classify(ok_inj, {"recovered": True}), RECOVERED)
        self.assertEqual(classify(ok_inj, {"recovered": False}), RECOVERY_FAILED)
        self.assertEqual(classify(bad_inj, {"recovered": True}),
                         INJECTION_NOT_ESTABLISHED)
        self.assertEqual(classify(ok_inj, None), MEASUREMENT_FAULT)
        self.assertEqual(classify(ok_inj, {"recovered": True}, natural_restart=True),
                         NATURAL_RESTART)

    def test_ledger_and_summarize(self):
        path = os.path.join(tempfile.mkdtemp(), "ledger.jsonl")
        led = TrialLedger(path)
        led.append({"trial_id": "C-F6-w1", "kind": "fault", "cell_id": "C-F6",
                    "classification": RECOVERED,
                    "metrics": {"auto_recovered": True, "M3_sec": 42.0, "M5": 0,
                                "M6": {"logical_duplication": False}, "M7": 0,
                                "M9": 0}})
        led.append({"trial_id": "C-F6-w2", "kind": "fault", "cell_id": "C-F6",
                    "classification": RECOVERY_FAILED,
                    "metrics": {"auto_recovered": False, "M3_sec": None, "M5": 1,
                                "M6": {"logical_duplication": True}, "M7": 1,
                                "M9": 1}})
        s = summarize(led.records())
        c = s["per_cell"]["C-F6"]
        self.assertEqual(c["submitted"], 2)
        self.assertEqual(c["recovered"], 1)
        self.assertEqual(c["M2_auto_recovery_rate"], 0.5)
        self.assertEqual(c["M3_median"], 42.0)
        self.assertEqual(c["M5"], 1)
        self.assertEqual(c["M6_logical_duplication"], 1)
        # fallen conditions stay in the table
        self.assertIn("C-F15", s["per_cell"])
        self.assertEqual(s["per_cell"]["C-F15"]["submitted"], 0)


if __name__ == "__main__":
    unittest.main()

import unittest

import tests  # noqa: F401
from cells import CELL_BY_ID
from metrics import compute_trial_metrics, anchor_time, m4_summary


def job(**kw):
    base = {"state": "completed", "turn_status": "completed",
            "created_at": 1000.0, "completed_at": 1030.0,
            "acknowledged_at": 1042.0}
    base.update(kw)
    return base


def recv(**kw):
    base = {"saved": True, "processed_count": 1, "duplicate_deliveries": 0,
            "duplicate_job_rows": 0, "duplicate_executions": 0,
            "send_attempts": 1}
    base.update(kw)
    return base


class TestMetrics(unittest.TestCase):
    def test_full_recovery(self):
        cell = CELL_BY_ID["C-F2"]
        inj = {"t_inject": 1010.0}
        m = compute_trial_metrics(cell, job(), recv(), inj, "completed")
        self.assertEqual(m["M1"], 1)
        self.assertTrue(m["recovered"])
        self.assertEqual(m["M3_sec"], 32.0)
        self.assertEqual(m["M5"], 0)
        self.assertEqual(m["M7"], 0)
        self.assertFalse(m["M6"]["logical_duplication"])

    def test_ack_missing_is_failure_and_over_m8(self):
        cell = CELL_BY_ID["C-F2"]
        m = compute_trial_metrics(cell, job(acknowledged_at=None), recv(),
                                  {"t_inject": 1010.0}, "completed")
        self.assertEqual(m["M1"], 0)
        self.assertIsNone(m["M3_sec"])

    def test_recovery_after_m8_is_failure(self):
        cell = CELL_BY_ID["C-F14"]  # M8 = 480
        m = compute_trial_metrics(cell, job(acknowledged_at=1010.0 + 481.0),
                                  recv(), {"t_inject": 1010.0}, "completed")
        self.assertEqual(m["M1"], 0)
        self.assertFalse(m["within_m8"])

    def test_logical_duplication_via_double_processing(self):
        cell = CELL_BY_ID["C-F6"]
        m = compute_trial_metrics(cell, job(), recv(processed_count=2),
                                  {"t_inject": 1000.0}, "completed")
        self.assertEqual(m["M1"], 0)
        self.assertTrue(m["M6"]["logical_duplication"])

    def test_duplicate_delivery_absorbed_is_not_logical(self):
        cell = CELL_BY_ID["C-F6"]
        m = compute_trial_metrics(cell, job(),
                                  recv(duplicate_deliveries=1, send_attempts=2),
                                  {"t_inject": 1000.0}, "completed")
        self.assertEqual(m["M1"], 1)
        self.assertFalse(m["M6"]["logical_duplication"])
        self.assertEqual(m["M6"]["duplicate_deliveries"], 1)

    def test_m5_result_loss(self):
        cell = CELL_BY_ID["C-F2"]
        m = compute_trial_metrics(cell, job(), recv(saved=False),
                                  {"t_inject": 1010.0}, "completed")
        self.assertEqual(m["M5"], 1)
        self.assertEqual(m["M1"], 0)

    def test_m7_state_disagreement(self):
        cell = CELL_BY_ID["C-F2"]
        m = compute_trial_metrics(cell, job(), recv(), {"t_inject": 1010.0},
                                  "interrupted")
        self.assertEqual(m["M7"], 1)
        self.assertEqual(m["M1"], 0)

    def test_m7_unknown_terminal(self):
        cell = CELL_BY_ID["C-F1-a"]
        m = compute_trial_metrics(cell, job(state="unknown", turn_status=None,
                                            acknowledged_at=None),
                                  recv(saved=False), {"t_inject": 1010.0}, None)
        self.assertEqual(m["M7"], 1)
        self.assertTrue(m["real_terminal_unknown"])

    def test_anchor_t2_uses_completed_at(self):
        cell = CELL_BY_ID["C-F6"]
        self.assertEqual(anchor_time(cell, job(), {}), 1030.0)

    def test_f10_surface_gap_recorded_separately(self):
        cell = CELL_BY_ID["C-F10"]
        j = job(state="failed", turn_status="failed")
        m = compute_trial_metrics(cell, j, recv(), {"t_inject": None},
                                  "failed", notification_written=False)
        self.assertEqual(m["surface_to_human"], {"satisfied": False, "gap": True})
        # the gap does not decide M1 either way: acked+saved+consistent => pass
        self.assertEqual(m["M1"], 1)

    def test_m4_summary(self):
        s = m4_summary([10.0, 20.0, 30.0], [8.0, 12.0])
        self.assertEqual(s["control_median"], 10.0)
        self.assertEqual(s["median_diff"], 10.0)
        self.assertEqual(s["max_diff"], 20.0)
        self.assertIsNone(m4_summary([], [1.0])["median_diff"])


if __name__ == "__main__":
    unittest.main()

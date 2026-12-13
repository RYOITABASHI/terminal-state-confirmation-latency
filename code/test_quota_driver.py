#!/usr/bin/env python3
"""quota_driver.py の単体テスト. FakeClock + 脚本化した run_slot /
run_probe で決定的に検証する（実デーモン・本番には接続しない）.
期待時刻はすべて手計算の既知の答え.

実行: python3 -m unittest test_quota_driver -v （drills/ ディレクトリで）
"""
import unittest

import common_harness as ch
import quota_driver as qd

BASE = 1_800_000_000.0

PROBE_OK = {"turn_status": "completed", "terminal_state": "completed",
            "output_nonempty": True}
PROBE_UL = {"turn_status": "failed", "terminal_state": "usage_limited",
            "output_nonempty": False}
PROBE_EMPTY = {"turn_status": "completed", "terminal_state": "completed",
               "output_nonempty": False}
PROBE_ERR = {"turn_status": "failed", "terminal_state": "failed",
             "output_nonempty": False, "error": True}
PROBE_TIMEOUT = {"turn_status": None, "terminal_state": None,
                 "output_nonempty": False, "timed_out": True}


def make_slots(n, waves=None):
    return [{"slot_id": f"S{i+1}", "execution_index": i + 1,
             "wave": (waves[i] if waves else 1)} for i in range(n)]


def rec(terminal_state):
    turn = {"completed": "completed", "usage_limited": "failed",
            "failed": "failed"}.get(terminal_state)
    return {"terminal_state": terminal_state, "turn_status": turn,
            "exec_failed": terminal_state == "failed"}


class Script:
    """脚本化した run_slot / run_probe. slot_script は slot_id ->
    挙動のリスト（レコード dict か送出する例外）. probe_script は
    プローブ結果のリスト（尽きたら PROBE_OK を返し続ける）."""

    def __init__(self, clock, slot_script, probe_script):
        self.clock = clock
        self.slot_script = {k: list(v) for k, v in slot_script.items()}
        self.probe_script = list(probe_script)
        self.probe_times = []
        self.submit_order = []

    def run_slot(self, slot):
        self.submit_order.append(slot["slot_id"])
        behavior = self.slot_script[slot["slot_id"]].pop(0)
        if isinstance(behavior, Exception):
            raise behavior
        return behavior

    def run_probe(self):
        self.probe_times.append(self.clock.now())
        if self.probe_script:
            return self.probe_script.pop(0)
        return PROBE_OK


def driver(clock, **kw):
    return qd.QuotaDriver(clock=clock, **kw)


class TestClassifyProbe(unittest.TestCase):
    def test_classifications(self):
        self.assertEqual(qd.classify_probe(PROBE_OK)[0], "recovered")
        self.assertEqual(qd.classify_probe(PROBE_UL)[0],
                         "quota_exhausted")
        # usage_limited は turn が completed でも未回復
        ul_turn_completed = {"turn_status": "completed",
                             "terminal_state": "usage_limited",
                             "output_nonempty": True}
        self.assertEqual(qd.classify_probe(ul_turn_completed)[0],
                         "quota_exhausted")
        self.assertEqual(qd.classify_probe(PROBE_EMPTY)[0],
                         "probe_failure")
        self.assertEqual(qd.classify_probe(PROBE_ERR)[0], "probe_failure")
        self.assertEqual(qd.classify_probe(PROBE_TIMEOUT)[0],
                         "probe_failure")

    def test_is_quota_rejection(self):
        self.assertTrue(qd.is_quota_rejection(
            qd.SubmissionRejected("x", status_code=429)))
        self.assertFalse(qd.is_quota_rejection(
            qd.SubmissionRejected("x", quota_related=False)))
        self.assertTrue(qd.is_quota_rejection(
            RuntimeError("HTTP 429 Too Many Requests")))
        self.assertFalse(qd.is_quota_rejection(
            RuntimeError("connection reset")))


class TestCleanRun(unittest.TestCase):
    def test_order_preserved_no_stops(self):
        clock = ch.FakeClock(BASE)
        slots = make_slots(4)
        script = Script(clock, {s["slot_id"]: [rec("completed")]
                                for s in slots}, [])
        m = driver(clock).run(list(reversed(slots)), script.run_slot,
                              script.run_probe)
        self.assertEqual(m["status"], "completed")
        self.assertEqual(m["slots_submitted"], ["S1", "S2", "S3", "S4"])
        self.assertEqual(m["stops"], [])
        self.assertEqual(m["unsubmitted_count"], 0)
        self.assertEqual(m["total_wait_sec"], 0.0)
        self.assertEqual(script.probe_times, [BASE])  # wave 境界の1回のみ

    def test_last_slot_usage_limited_no_stop(self):
        clock = ch.FakeClock(BASE)
        slots = make_slots(2)
        script = Script(clock, {"S1": [rec("completed")],
                                "S2": [rec("usage_limited")]}, [])
        m = driver(clock).run(slots, script.run_slot, script.run_probe)
        self.assertEqual(m["status"], "completed")
        self.assertEqual(m["stops"], [])  # 後続が無いので停止手続きなし


class TestStopAndResume(unittest.TestCase):
    def test_usage_limited_stop_probe_resume(self):
        clock = ch.FakeClock(BASE)
        slots = make_slots(4)
        script = Script(
            clock,
            {"S1": [rec("completed")], "S2": [rec("usage_limited")],
             "S3": [rec("completed")], "S4": [rec("completed")]},
            [PROBE_OK,            # wave 境界
             PROBE_UL, PROBE_OK])  # 停止中のプローブ
        m = driver(clock).run(slots, script.run_slot, script.run_probe)
        self.assertEqual(m["status"], "completed")
        self.assertEqual(m["slots_submitted"],
                         ["S1", "S2", "S3", "S4"])
        self.assertEqual(len(m["stops"]), 1)
        stop = m["stops"][0]
        self.assertEqual(stop["trigger"], "usage_limited")
        self.assertEqual(stop["outcome"], "resumed")
        self.assertEqual([p["classification"] for p in stop["probes"]],
                         ["quota_exhausted", "recovered"])
        # 待機は 30分 × 2 プローブ = 3600秒
        self.assertEqual(m["total_wait_sec"], 3600.0)
        self.assertEqual(m["waits"][0]["slot_id"], "S3")
        self.assertEqual(m["waits"][0]["outcome"], "submitted_after_wait")
        # 残クォータ: 取得元未設定のため「取得できない旨」が記録される
        self.assertFalse(stop["remaining_quota_at_stop"]["available"])
        self.assertFalse(stop["remaining_quota_at_resume"]["available"])

    def test_probe_failures_do_not_resume(self):
        clock = ch.FakeClock(BASE)
        slots = make_slots(2)
        script = Script(
            clock,
            {"S1": [rec("usage_limited")], "S2": [rec("completed")]},
            [PROBE_OK, PROBE_EMPTY, PROBE_ERR, PROBE_TIMEOUT, PROBE_OK])
        m = driver(clock).run(slots, script.run_slot, script.run_probe)
        self.assertEqual(m["status"], "completed")
        classes = [p["classification"] for p in m["stops"][0]["probes"]]
        self.assertEqual(classes, ["probe_failure", "probe_failure",
                                   "probe_failure", "recovered"])
        self.assertEqual(m["total_wait_sec"], 4 * 1800.0)

    def test_remaining_quota_recorded_when_available(self):
        clock = ch.FakeClock(BASE)
        slots = make_slots(2)
        script = Script(clock, {"S1": [rec("usage_limited")],
                                "S2": [rec("completed")]},
                        [PROBE_OK, PROBE_OK])
        values = iter([{"remaining_requests": 0},
                       {"remaining_requests": 120}])
        d = driver(clock, remaining_quota_fn=lambda: next(values))
        m = d.run(slots, script.run_slot, script.run_probe)
        stop = m["stops"][0]
        self.assertEqual(stop["remaining_quota_at_stop"],
                         {"available": True,
                          "value": {"remaining_requests": 0}})
        self.assertEqual(stop["remaining_quota_at_resume"],
                         {"available": True,
                          "value": {"remaining_requests": 120}})


class TestSubmissionRejected(unittest.TestCase):
    def test_rejection_is_wait_not_retry(self):
        clock = ch.FakeClock(BASE)
        slots = make_slots(3)
        script = Script(
            clock,
            {"S1": [rec("completed")],
             "S2": [qd.SubmissionRejected("HTTP 429", status_code=429),
                    rec("completed")],
             "S3": [rec("completed")]},
            [PROBE_OK, PROBE_OK])
        m = driver(clock).run(slots, script.run_slot, script.run_probe)
        self.assertEqual(m["status"], "completed")
        # S2 の投入は回復後の1回だけ（未投入の待機を挟む）
        self.assertEqual(m["slots_submitted"], ["S1", "S2", "S3"])
        self.assertEqual(script.submit_order, ["S1", "S2", "S2", "S3"])
        stop = m["stops"][0]
        self.assertEqual(stop["trigger"], "submission_rejected")
        self.assertEqual(m["waits"][0]["slot_id"], "S2")
        kinds = [e["kind"] for e in m["events"]]
        self.assertIn("submission_rejected_wait", kinds)

    def test_generic_429_exception_is_wait(self):
        clock = ch.FakeClock(BASE)
        slots = make_slots(1)
        script = Script(
            clock,
            {"S1": [RuntimeError("HTTP 429 Too Many Requests"),
                    rec("completed")]},
            [PROBE_OK, PROBE_OK])
        m = driver(clock).run(slots, script.run_slot, script.run_probe)
        self.assertEqual(m["status"], "completed")
        self.assertEqual(m["stops"][0]["trigger"], "submission_rejected")

    def test_non_quota_exception_propagates(self):
        clock = ch.FakeClock(BASE)
        slots = make_slots(1)
        script = Script(clock,
                        {"S1": [RuntimeError("daemon exploded")]}, [])
        with self.assertRaises(RuntimeError):
            driver(clock).run(slots, script.run_slot, script.run_probe)


class TestFlapping(unittest.TestCase):
    def test_escalation_and_circuit_breaker(self):
        clock = ch.FakeClock(BASE)
        slots = make_slots(5)
        script = Script(
            clock,
            {"S1": [rec("usage_limited")], "S2": [rec("usage_limited")],
             "S3": [rec("usage_limited")], "S4": [rec("completed")],
             "S5": [rec("completed")]},
            [PROBE_OK,   # wave 境界
             PROBE_OK,   # 停止1（usage_limited）の再開プローブ
             PROBE_OK])  # 停止2（flapping）の再開プローブ
        m = driver(clock).run(slots, script.run_slot, script.run_probe)
        self.assertEqual(m["status"], "aborted")
        self.assertEqual(m["abort_reason"]["kind"],
                         "flapping_circuit_breaker")
        self.assertEqual(m["slots_unsubmitted"], ["S4", "S5"])
        self.assertEqual(m["unsubmitted_count"], 2)
        self.assertEqual(len(m["stops"]), 2)
        # 停止1は通常間隔30分, フラッピングによる停止2は2時間に
        # エスカレーションしている
        self.assertEqual(m["stops"][0]["probe_interval_sec"], 1800.0)
        self.assertEqual(m["stops"][1]["probe_interval_sec"], 7200.0)
        stop2_start = m["stops"][1]["started_at"]
        probe2_at = m["stops"][1]["probes"][0]["at"]
        self.assertEqual(probe2_at - stop2_start, 7200.0)
        kinds = [e["kind"] for e in m["events"]]
        self.assertEqual(kinds.count("flapping_detected"), 2)

    def test_single_flapping_then_normal_resets_streak(self):
        clock = ch.FakeClock(BASE)
        slots = make_slots(5)
        script = Script(
            clock,
            {"S1": [rec("usage_limited")], "S2": [rec("usage_limited")],
             "S3": [rec("completed")], "S4": [rec("usage_limited")],
             "S5": [rec("completed")]},
            [PROBE_OK] * 4)
        m = driver(clock).run(slots, script.run_slot, script.run_probe)
        # S3 が正常に終端した時点で連続はリセットされ, S4 の 3-Q は
        # 通常の停止として扱われる（打ち切りにならない）
        self.assertEqual(m["status"], "completed")
        self.assertEqual([s["trigger"] for s in m["stops"]],
                         ["usage_limited", "flapping", "usage_limited"])


class TestWaitLimits(unittest.TestCase):
    def test_per_stop_limit_aborts(self):
        clock = ch.FakeClock(BASE)
        slots = make_slots(3)
        script = Script(
            clock,
            {"S1": [rec("usage_limited")], "S2": [rec("completed")],
             "S3": [rec("completed")]},
            [PROBE_OK] + [PROBE_UL] * 100)
        m = driver(clock).run(slots, script.run_slot, script.run_probe)
        self.assertEqual(m["status"], "aborted")
        self.assertEqual(m["abort_reason"]["kind"], "max_wait_per_stop")
        # 30分間隔で24時間 = 48回のプローブの後に打ち切り
        self.assertEqual(len(m["stops"][0]["probes"]), 48)
        self.assertEqual(m["total_wait_sec"], 86400.0)
        self.assertEqual(m["slots_unsubmitted"], ["S2", "S3"])
        self.assertEqual(m["waits"][0]["outcome"], "unsubmitted_aborted")

    def test_cumulative_limit_aborts(self):
        clock = ch.FakeClock(BASE)
        slots = make_slots(3)
        script = Script(
            clock,
            {"S1": [rec("usage_limited")], "S2": [rec("usage_limited")],
             "S3": [rec("completed")]},
            [PROBE_OK, PROBE_UL, PROBE_OK] + [PROBE_UL] * 20)
        d = driver(clock, max_wait_per_stop_sec=10 * 86400.0,
                   max_cumulative_wait_sec=10800.0)
        m = d.run(slots, script.run_slot, script.run_probe)
        self.assertEqual(m["status"], "aborted")
        self.assertEqual(m["abort_reason"]["kind"],
                         "max_cumulative_wait")
        # 停止1で3600秒（UL→OK）, 停止2で残り7200秒を使い切る
        self.assertEqual(m["total_wait_sec"], 10800.0)
        self.assertEqual(m["slots_unsubmitted"], ["S3"])


class TestWaveBoundary(unittest.TestCase):
    def test_preprobe_shortage_starts_wave_in_wait(self):
        clock = ch.FakeClock(BASE)
        slots = make_slots(4, waves=[1, 1, 2, 2])
        script = Script(
            clock,
            {s["slot_id"]: [rec("completed")] for s in slots},
            [PROBE_OK,    # wave 1 境界
             PROBE_UL,    # wave 2 境界で不足が判明
             PROBE_OK])   # 停止中の再開プローブ
        m = driver(clock).run(slots, script.run_slot, script.run_probe)
        self.assertEqual(m["status"], "completed")
        self.assertEqual(len(m["stops"]), 1)
        self.assertEqual(m["stops"][0]["trigger"],
                         "wave_boundary_preprobe")
        self.assertEqual(m["waits"][0]["slot_id"], "S3")

    def test_preprobe_inconclusive_proceeds(self):
        clock = ch.FakeClock(BASE)
        slots = make_slots(2, waves=[1, 2])
        script = Script(
            clock,
            {s["slot_id"]: [rec("completed")] for s in slots},
            [PROBE_OK, PROBE_ERR])  # wave 2 境界は基盤エラー（不足でない）
        m = driver(clock).run(slots, script.run_slot, script.run_probe)
        self.assertEqual(m["status"], "completed")
        self.assertEqual(m["stops"], [])
        kinds = [e["kind"] for e in m["events"]]
        self.assertIn("wave_preprobe_inconclusive", kinds)


if __name__ == "__main__":
    unittest.main()

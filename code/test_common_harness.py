#!/usr/bin/env python3
"""common_harness.py の単体テスト. FakeBackend + FakeClock で決定的に検証する
（実デーモン・本番には接続しない）. 期待時刻はすべて手計算の既知の答え.

実行: python3 -m unittest test_common_harness -v （drills/ ディレクトリで）
"""
import os, tempfile, unittest

import aggregate as ag
import common_harness as ch

BASE = 1_800_000_000.0


def task(task_id="T", prompt="do it"):
    return {"task_id": task_id, "prompt": prompt}


def trio(plans, clock_start=BASE):
    clock = ch.FakeClock(clock_start)
    return ch.FakeBackend(clock, plans), clock


class TestB3Runner(unittest.TestCase):
    def test_event_driven_record(self):
        be, clock = trio([{"delay_sec": 120, "outcome": "completed"}])
        r = ch.B3Runner(be, clock=clock)
        rec = r.run(task())
        self.assertEqual(rec["arm"], "B3")
        self.assertAlmostEqual(rec["t1"], BASE)
        self.assertAlmostEqual(rec["t2"], BASE + 120)       # task_complete
        self.assertAlmostEqual(rec["t3"], BASE + 120.05)    # 制御側の完了記録
        self.assertEqual(rec["turn_status"], "completed")
        self.assertFalse(rec["exec_failed"])
        self.assertTrue(ch.validate_record(rec))

    def test_interrupted_record(self):
        be, clock = trio([{"delay_sec": 30, "outcome": "interrupted"}])
        rec = ch.B3Runner(be, clock=clock).run(task())
        self.assertTrue(rec["interrupted"])
        self.assertIsNone(rec["t2"])          # 中断では task_complete が無い
        self.assertIsNotNone(rec["t3"])       # T3 は存在する（第2弾の実証どおり）
        self.assertFalse(rec["exec_failed"])

    def test_timeout_is_exec_failed(self):
        be, clock = trio([{"delay_sec": 0, "outcome": "never"}])
        rec = ch.B3Runner(be, clock=clock, timeout_sec=100).run(task())
        self.assertIsNone(rec["t3"])
        self.assertTrue(rec["exec_failed"])   # タイムアウト = 実行失敗 (§3.5)

    def test_empty_result_is_exec_failed(self):
        be, clock = trio([{"delay_sec": 10, "outcome": "empty"}])
        rec = ch.B3Runner(be, clock=clock).run(task())
        self.assertEqual(rec["turn_status"], "completed")
        self.assertTrue(rec["exec_failed"])   # 結果が空 = 実行失敗 (§3.5)


class TestB2Runner(unittest.TestCase):
    def test_main_grid_detection(self):
        # 完了は +1000 秒. Δ=900 のグリッドでは +1800 の照会で初めて検知する
        be, clock = trio([{"delay_sec": 1000, "outcome": "completed"}])
        r = ch.B2Runner(be, clock=clock, poll_interval_sec=900)
        rec = r.run(task())
        self.assertAlmostEqual(rec["t3"], BASE + 1800)
        self.assertAlmostEqual(rec["t2"], BASE + 1000)
        # 照会は +0 (running), +900 (running), +1800 (terminal) の 3 回
        self.assertEqual(len(r.poll_log), 3)
        self.assertEqual([e["observed_terminal"] for e in r.poll_log],
                         [False, False, True])

    def test_sensitivity_derivation_from_base_log(self):
        # 基礎間隔 60 秒で全照会を記録し, Δ'=900 の検知時刻を間引きで導出
        be, clock = trio([{"delay_sec": 1000, "outcome": "completed"}])
        r = ch.B2Runner(be, clock=clock, poll_interval_sec=60,
                        record_until_limit=True, obs_limit_sec=3600)
        rec = r.run(task())
        # 基礎間隔では +1020 の照会で検知する
        self.assertAlmostEqual(rec["t3"], BASE + 1020)
        derived = ch.derive_t3_from_poll_log(r.poll_log, 900, BASE)
        self.assertAlmostEqual(derived, BASE + 1800)
        # Δ'=300 では +1200 （グリッド 0,300,600,900 は未完了, 1200 で検知）
        derived300 = ch.derive_t3_from_poll_log(r.poll_log, 300, BASE)
        self.assertAlmostEqual(derived300, BASE + 1200)


class TestB1Runner(unittest.TestCase):
    def test_wake_schedule_required(self):
        be, clock = trio([])
        with self.assertRaises(ValueError):
            ch.B1Runner(be, clock=clock)

    def test_wake_detection(self):
        # 完了 +1000 秒, 起床間隔 600 → +1200 の起床で検知
        be, clock = trio([{"delay_sec": 1000, "outcome": "completed"}])
        r = ch.B1Runner(be, clock=clock, wake_interval_sec=600)
        rec = r.run(task())
        self.assertAlmostEqual(rec["t3"], BASE + 1200)

    def test_safety_net_can_detect_earlier(self):
        # 完了 +850 秒. 起床 600 間隔では +1200 だが, 安全網 900 が +900 で検知
        be, clock = trio([{"delay_sec": 850, "outcome": "completed"}])
        r = ch.B1Runner(be, clock=clock, wake_interval_sec=600,
                        safety_net_interval_sec=900)
        rec = r.run(task())
        self.assertAlmostEqual(rec["t3"], BASE + 900)


class TestV3Arms(unittest.TestCase):
    """v3 条件コード (B2B／B2R) と位相オフセット・cpu_sec の検証 (A6 前提)."""

    def test_b2b_record_validates(self):
        be, clock = trio([{"delay_sec": 100, "outcome": "completed"}])
        r = ch.B2Runner(be, clock=clock, poll_interval_sec=30,
                        arm_label="B2B")
        rec = r.run(task())
        self.assertEqual(rec["arm"], "B2B")
        self.assertTrue(ch.validate_record(rec))
        # Δ=30 のグリッド: +0 (running), +30, +60, +90, +120 (terminal)
        self.assertAlmostEqual(rec["t3"], BASE + 120)
        self.assertTrue(all("cpu_sec" in e for e in r.poll_log))

    def test_b2r_record_validates(self):
        be, clock = trio([{"delay_sec": 100, "outcome": "completed"}])
        r = ch.B2Runner(be, clock=clock, poll_interval_sec=900,
                        arm_label="B2R")
        rec = r.run(task())
        self.assertEqual(rec["arm"], "B2R")
        self.assertTrue(ch.validate_record(rec))

    def test_unknown_arm_label_rejected(self):
        be, clock = trio([])
        with self.assertRaises(ValueError):
            ch.B2Runner(be, clock=clock, arm_label="B9")

    def test_phase_offset_shifts_grid(self):
        # 位相 +10 秒: 照会は +10, +40, +70, +100, +130. 完了 +100 でも
        # +100 の照会は完了と同時刻 (状態は running 扱い: FakeBackend は
        # now < done_at で running, now == done_at で終端) → +100 で検知.
        be, clock = trio([{"delay_sec": 100, "outcome": "completed"}])
        r = ch.B2Runner(be, clock=clock, poll_interval_sec=30,
                        arm_label="B2B", phase_offset_sec=10)
        rec = r.run(task())
        scheds = [e["scheduled"] for e in r.poll_log]
        self.assertEqual(scheds, [BASE + 10, BASE + 40, BASE + 70,
                                  BASE + 100])
        self.assertAlmostEqual(rec["t3"], BASE + 100)
        # 間引き導出も位相を渡せば同じグリッドで導出できる
        derived = ch.derive_t3_from_poll_log(
            r.poll_log, 30, BASE, phase_offset_sec=10)
        self.assertAlmostEqual(derived, BASE + 100)

    def test_b3_collation_t3_source(self):
        be, clock = trio([{"delay_sec": 120, "outcome": "completed"}])
        r = ch.B3Runner(be, clock=clock, t3_source="collation")
        rec = r.run(task())
        # 照合時刻 = wait_terminal が終端を返した時刻 (FakeClock では
        # 完了時刻そのもの). 代理値 (完了記録時刻) は別に残る.
        self.assertAlmostEqual(rec["t3"], BASE + 120)
        self.assertAlmostEqual(r.last_t3_proxy, BASE + 120.05)
        self.assertAlmostEqual(r.last_t3_collation, BASE + 120)


class TestTerminalState(unittest.TestCase):
    """terminal_state フィールド (2026-12-12, A9 残件対応): 両ランナーが
    終端状態そのものを記録することと, 検証の後方互換を確認する."""

    def test_b3_outcomes_carry_terminal_state(self):
        cases = [("completed", "completed"), ("failed", "failed"),
                 ("interrupted", "interrupted"),
                 ("usage_limited", "usage_limited"),
                 ("empty", "completed")]
        for outcome, expected in cases:
            be, clock = trio([{"delay_sec": 10, "outcome": outcome}])
            rec = ch.B3Runner(be, clock=clock).run(task())
            self.assertEqual(rec["terminal_state"], expected, outcome)
            self.assertTrue(ch.validate_record(rec))

    def test_b2_outcomes_carry_terminal_state(self):
        be, clock = trio([{"delay_sec": 100, "outcome": "completed"}])
        rec = ch.B2Runner(be, clock=clock, poll_interval_sec=900,
                          arm_label="B2B").run(task())
        self.assertEqual(rec["terminal_state"], "completed")
        be, clock = trio([{"delay_sec": 100, "outcome": "usage_limited"}])
        rec = ch.B2Runner(be, clock=clock, poll_interval_sec=900,
                          arm_label="B2B").run(task())
        self.assertEqual(rec["terminal_state"], "usage_limited")

    def test_no_terminal_state_when_never_terminal(self):
        # タイムアウト（終端未到達）では terminal_state は None
        be, clock = trio([{"delay_sec": 0, "outcome": "never"}])
        rec = ch.B3Runner(be, clock=clock, timeout_sec=100).run(task())
        self.assertIsNone(rec["terminal_state"])
        self.assertTrue(rec["exec_failed"])

    def test_validate_accepts_legacy_record_without_field(self):
        # 既存レコード（フィールド欠落）は「終端状態不明」として許容する
        be, clock = trio([{"delay_sec": 1, "outcome": "completed"}])
        rec = ch.B3Runner(be, clock=clock).run(task())
        del rec["terminal_state"]
        self.assertTrue(ch.validate_record(rec))

    def test_validate_rejects_unknown_terminal_state(self):
        be, clock = trio([{"delay_sec": 1, "outcome": "completed"}])
        rec = ch.B3Runner(be, clock=clock).run(task())
        rec["terminal_state"] = "bogus"
        with self.assertRaises(ValueError):
            ch.validate_record(rec)

    def test_sink_roundtrip_includes_field(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "records.jsonl")
            sink = ch.RecordSink(path)
            # 2件書く（load_jobs は1行だけのファイルを単一 JSON として
            # 解釈する既存の癖があるため）
            be, clock = trio([{"delay_sec": 5, "outcome": "completed"},
                              {"delay_sec": 5, "outcome": "usage_limited"}])
            ch.run_tasks(ch.B3Runner(be, clock=clock),
                         [task("A"), task("B")], sink=sink)
            jobs = ag.load_jobs(path)
            self.assertEqual(len(jobs), 2)
            self.assertEqual(jobs[0]["terminal_state"], "completed")
            self.assertEqual(jobs[1]["terminal_state"], "usage_limited")


class TestPrepareSlotWorkdir(unittest.TestCase):
    """A5: スロット独立初期コピーの生成・検証 (実ファイル系)."""

    def _make_repo(self, root):
        src = os.path.join(root, "fixtures", "T-99", "input", "sub")
        os.makedirs(src)
        with open(os.path.join(src, "a.txt"), "w") as fh:
            fh.write("alpha")
        with open(os.path.join(root, "fixtures", "T-99", "input",
                               "b.txt"), "w") as fh:
            fh.write("beta")
        master, _ = ch.fixture_manifest_sha256(
            os.path.join(root, "fixtures", "T-99", "input"))
        task_d = {"task_id": "T-99",
                  "fixture_ref": {"id": "fixtures/T-99/input",
                                  "manifest_sha256": master},
                  "instruction": "work in fixtures-run/{slot_id} please"}
        slot = {"slot_id": "EB-T-99-B3-R1",
                "workdir": "fixtures-run/EB-T-99-B3-R1",
                "fixture_manifest_sha256": master}
        return task_d, slot

    def test_prepare_and_isolation(self):
        with tempfile.TemporaryDirectory() as root:
            task_d, slot = self._make_repo(root)
            out = ch.prepare_slot_workdir(slot, task_d, root)
            self.assertTrue(os.path.exists(
                os.path.join(out["workdir"], "sub", "a.txt")))
            self.assertEqual(
                out["instruction"],
                "work in fixtures-run/EB-T-99-B3-R1 please")
            # 再準備すると前回の成果物は残らない
            with open(os.path.join(out["workdir"], "leftover.txt"),
                      "w") as fh:
                fh.write("x")
            ch.prepare_slot_workdir(slot, task_d, root)
            self.assertFalse(os.path.exists(
                os.path.join(out["workdir"], "leftover.txt")))

    def test_manifest_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            task_d, slot = self._make_repo(root)
            slot = dict(slot, fixture_manifest_sha256="0" * 64)
            with self.assertRaises(ValueError):
                ch.prepare_slot_workdir(slot, task_d, root)


class TestSinkAndAggregateIntegration(unittest.TestCase):
    def test_records_flow_into_aggregate(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "records.jsonl")
            sink = ch.RecordSink(path)
            # B2: 2 タスクとも完了 +1000 秒 → 回収時間は 800 秒 = 13.33 分
            be2, ck2 = trio([{"delay_sec": 1000, "outcome": "completed"},
                             {"delay_sec": 1000, "outcome": "completed"}])
            b2 = ch.B2Runner(be2, clock=ck2, poll_interval_sec=900)
            ch.run_tasks(b2, [task("A"), task("B")], sink=sink)
            # B3: 2 タスクとも即時検知 → 回収時間はほぼ 0
            be3, ck3 = trio([{"delay_sec": 120, "outcome": "completed"},
                             {"delay_sec": 120, "outcome": "completed"}])
            b3 = ch.B3Runner(be3, clock=ck3)
            ch.run_tasks(b3, [task("A"), task("B")], sink=sink)

            jobs = ag.load_jobs(path)
            self.assertEqual(len(jobs), 4)
            r = ag.aggregate(jobs)
            self.assertEqual(r["classification"]["total_submitted"], 4)
            self.assertEqual(r["classification"]["state1_recovered"], 4)
            self.assertEqual(r["main_comparison"]["summary"]["n_tasks"], 2)
            self.assertEqual(r["main_comparison"]["judgment"],
                             "h1_supported")

    def test_validate_record_rejects_missing_field(self):
        be, clock = trio([{"delay_sec": 1, "outcome": "completed"}])
        rec = ch.B3Runner(be, clock=clock).run(task())
        del rec["t3"]
        with self.assertRaises(ValueError):
            ch.validate_record(rec)


if __name__ == "__main__":
    unittest.main()

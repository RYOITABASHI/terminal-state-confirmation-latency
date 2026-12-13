#!/usr/bin/env python3
"""aggregate.py の単体テスト. 期待値はすべて手計算で固定した既知の答え.

実行: python3 -m unittest test_aggregate -v （drills/ ディレクトリで）
"""
import math, unittest

import aggregate as ag

BASE = 1_800_000_000.0  # 任意の基準 epoch 秒


def job(task, arm, t2_min=None, t3_min=None, trial=1, **kw):
    """分単位で組み立てるテスト用ジョブ. t1 は BASE, t2/t3 は BASE からの分."""
    j = {"job_id": kw.pop("job_id", f"{task}-{arm}-{trial}"),
         "task_id": task, "arm": arm, "trial": trial,
         "t1": BASE,
         "t2": None if t2_min is None else BASE + t2_min * 60.0,
         "t3": None if t3_min is None else BASE + t3_min * 60.0,
         "turn_status": "completed", "interrupted": False,
         "cancelled": False, "exec_failed": False, "exec_count": 1,
         "obs_end": BASE + 120 * 60.0, "observed_until": None}
    j.update(kw)
    return j


class TestRestrictedMinutes(unittest.TestCase):
    def test_recovered_below_tau(self):
        v, kind = ag.restricted_minutes(job("T", "B3", t2_min=10, t3_min=12))
        self.assertEqual(kind, "recovered")
        self.assertAlmostEqual(v, 2.0)

    def test_tau_cap_on_recovered(self):
        # 回収まで 45 分 → τ=30 で制限される
        v, kind = ag.restricted_minutes(job("T", "B2", t2_min=10, t3_min=55))
        self.assertEqual(kind, "recovered")
        self.assertAlmostEqual(v, 30.0)

    def test_unrecovered_observed_past_tau(self):
        # τ まで観測して未回収 → τ
        j = job("T", "B2", t2_min=10, t3_min=None)
        v, kind = ag.restricted_minutes(j)
        self.assertEqual(kind, "capped_at_tau")
        self.assertAlmostEqual(v, 30.0)

    def test_mid_censored(self):
        # 観測が T2+10分 で途切れた → 主集約から外れる
        j = job("T", "B2", t2_min=10, t3_min=None,
                obs_end=BASE + 20 * 60.0)
        v, kind = ag.restricted_minutes(j)
        self.assertEqual(kind, "mid_censored")
        self.assertIsNone(v)

    def test_negative_interval_is_data_error(self):
        v, kind = ag.restricted_minutes(job("T", "B3", t2_min=10, t3_min=9))
        self.assertEqual(kind, "data_error")
        self.assertIsNone(v)


class TestMainJudgment(unittest.TestCase):
    def _dataset_a(self):
        # タスク内差 (B3-B2) = [-8, -7.5, -8.5, -7] になる構成
        spec = {"A": (10.0, 2.0), "B": (9.0, 1.5),
                "C": (11.0, 2.5), "D": (8.0, 1.0)}
        jobs = []
        for task, (b2_rec, b3_rec) in spec.items():
            jobs.append(job(task, "B2", t2_min=5, t3_min=5 + b2_rec))
            jobs.append(job(task, "B3", t2_min=5, t3_min=5 + b3_rec))
        return jobs

    def test_known_answer_supported(self):
        r = ag.aggregate(self._dataset_a())
        s = r["main_comparison"]["summary"]
        self.assertEqual(s["n_tasks"], 4)
        # 平均差 = (-8 -7.5 -8.5 -7)/4 = -7.75
        self.assertAlmostEqual(s["mean_diff_min"], -7.75, places=9)
        # 分散: 偏差 (-0.25, 0.25, -0.75, 0.75) の二乗和 1.25 → var = 1.25/3
        # SE = sqrt(var)/sqrt(4), 半幅 = t(0.975, df=3)=3.1824463... × SE
        expected_half = 3.182446305284263 * math.sqrt(1.25 / 3.0) / 2.0
        self.assertAlmostEqual(s["half_width_min"], expected_half, places=6)
        self.assertAlmostEqual(s["ci95"][0], -7.75 - expected_half, places=6)
        self.assertAlmostEqual(s["ci95"][1], -7.75 + expected_half, places=6)
        # 半幅 ≈1.027 <= 2 かつ CI 上限 < 0 → H1 支持
        self.assertEqual(r["main_comparison"]["judgment"], "h1_supported")

    def test_equal_weight_per_task(self):
        # 繰り返し数が違ってもタスクは等重み: task A に B3 を 3 試行入れても
        # タスク内平均で 1 本化されることを確認する
        jobs = self._dataset_a()
        jobs.append(job("A", "B3", t2_min=5, t3_min=7, trial=2))
        jobs.append(job("A", "B3", t2_min=5, t3_min=7, trial=3))
        r = ag.aggregate(jobs)
        s = r["main_comparison"]["summary"]
        self.assertEqual(s["n_tasks"], 4)
        self.assertAlmostEqual(s["mean_diff_min"], -7.75, places=9)

    def test_insufficient_precision(self):
        # 差がばらつく構成: diffs = [-20, +5] → 平均 -7.5, 半幅は巨大 → 判定保留
        jobs = [job("A", "B2", t2_min=5, t3_min=25),
                job("A", "B3", t2_min=5, t3_min=5),
                job("B", "B2", t2_min=5, t3_min=10),
                job("B", "B3", t2_min=5, t3_min=15)]
        r = ag.aggregate(jobs)
        self.assertEqual(r["main_comparison"]["judgment"],
                         "insufficient_precision")

    def test_not_supported(self):
        # B3 が一貫して遅い: diffs = [+5, +5, +5, +5] → 半幅 0, CI は正側
        jobs = []
        for t in "ABCD":
            jobs.append(job(t, "B2", t2_min=5, t3_min=6))
            jobs.append(job(t, "B3", t2_min=5, t3_min=11))
        r = ag.aggregate(jobs)
        s = r["main_comparison"]["summary"]
        self.assertAlmostEqual(s["mean_diff_min"], 5.0, places=9)
        self.assertAlmostEqual(s["half_width_min"], 0.0, places=9)
        self.assertEqual(r["main_comparison"]["judgment"], "h1_not_supported")

    def test_noncomputable_task_reported(self):
        jobs = self._dataset_a()
        # task E: B3 側が全件途中打切り → 対応差が作れない
        jobs.append(job("E", "B2", t2_min=5, t3_min=15))
        jobs.append(job("E", "B3", t2_min=5, t3_min=None,
                        obs_end=BASE + 15 * 60.0))
        r = ag.aggregate(jobs)
        missing = r["main_comparison"]["noncomputable_tasks"]
        self.assertEqual([m["task_id"] for m in missing], ["E"])
        self.assertEqual(r["main_comparison"]["summary"]["n_tasks"], 4)
        # 途中打切りは感度表示に下限 10 分 (観測 T2+10分) ・上限 τ で出る
        sens = r["mid_censored_sensitivity"]
        self.assertEqual(len(sens), 1)
        self.assertAlmostEqual(sens[0]["lower_min"], 10.0)
        self.assertAlmostEqual(sens[0]["upper_min"], 30.0)


class TestClassification(unittest.TestCase):
    def test_six_states_and_interrupted(self):
        jobs = [
            job("T", "B3", t2_min=5, t3_min=6),                       # 状態1
            job("T", "B3", t2_min=5, t3_min=None),                    # 状態2
            job("T", "B3", exec_failed=True, turn_status="failed"),   # 状態3
            job("T", "B3", cancelled=True, turn_status=None),         # 状態4
            job("T", "B3", t2_min=None, turn_status="failed"),        # 状態5
            job("T", "B3", t2_min=None, turn_status="completed"),     # 状態5+計測欠測
            job("T", "B3", t2_min=5, t3_min=6, exec_count=3),         # 状態1+状態6事象
            job("T", "B3", t2_min=None, interrupted=True,
                turn_status="interrupted"),                           # 中断（別掲）
        ]
        c = ag.aggregate(jobs)["classification"]
        self.assertEqual(c["total_submitted"], 8)
        self.assertEqual(c["state1_recovered"], 2)
        self.assertEqual(c["state2_unrecovered"], 1)
        self.assertEqual(c["state3_exec_failed"], 1)
        self.assertEqual(c["state4_cancelled"], 1)
        self.assertEqual(c["state5_t2_unknown"], 2)
        self.assertEqual(c["state6_duplicate_events"], 1)
        self.assertEqual(c["measurement_missing_within_state5"], 1)
        self.assertEqual(c["interrupted_separate"], 1)
        self.assertAlmostEqual(c["interrupted_rate"], 1 / 8)

    def test_interrupted_excluded_from_main_and_rate(self):
        jobs = [job("T", "B3", t2_min=5, t3_min=6),
                job("T", "B3", t2_min=None, interrupted=True,
                    turn_status="interrupted")]
        r = ag.aggregate(jobs)
        self.assertEqual(r["per_arm"]["B3"]["eligible"], 1)
        self.assertEqual(r["per_arm"]["B3"]["interrupted"], 1)


class TestAchievementRate(unittest.TestCase):
    def test_known_answer_95_percent(self):
        jobs = []
        for i in range(19):  # 19 件は 5 分以内に回収
            jobs.append(job("T", "B3", t2_min=10, t3_min=13, trial=i + 1))
        jobs.append(job("T", "B3", t2_min=10, t3_min=16, trial=20))  # 6 分
        jobs.append(job("T", "B3", t2_min=None, interrupted=True,
                        turn_status="interrupted", trial=21))  # 分母に入らない
        r = ag.aggregate(jobs)
        b3 = r["per_arm"]["B3"]
        self.assertEqual(b3["eligible"], 20)
        self.assertEqual(b3["achievement_numerator"], 19)
        self.assertEqual(b3["achievement_denominator"], 20)
        self.assertAlmostEqual(b3["achievement_rate"], 0.95)
        self.assertTrue(r["main_comparison"]["b3_achievement_pass"])

    def test_unrecovered_past_threshold_not_achieved(self):
        jobs = [job("T", "B3", t2_min=10, t3_min=None)]
        b3 = ag.aggregate(jobs)["per_arm"]["B3"]
        self.assertEqual(b3["achievement_numerator"], 0)
        self.assertAlmostEqual(b3["achievement_rate"], 0.0)


class TestEligibility(unittest.TestCase):
    def test_verification_failure_path_is_eligible(self):
        # turn は completed で終わり T2 が取れるジョブは, 結果の検証が
        # 失敗していても主解析対象 (§2.3). ここでは turn_status で表す.
        j = job("T", "B3", t2_min=5, t3_min=6)
        self.assertTrue(ag.eligible(j))

    def test_turn_failed_not_eligible_even_with_t2(self):
        j = job("T", "B3", t2_min=5, t3_min=6, turn_status="failed")
        self.assertFalse(ag.eligible(j))

    def test_exec_failed_not_eligible_even_with_t2_t3(self):
        # 状態3（実行失敗）は turn completed + T2 同定可でも適格でない
        # （§3.1 の分類と主 estimand の整合. 2026-12-12 の端ケース修正）
        j = job("T", "B3", t2_min=5, t3_min=6, exec_failed=True)
        self.assertFalse(ag.eligible(j))

    def test_usage_limited_not_eligible(self):
        j = job("T", "B3", t2_min=5, t3_min=6,
                terminal_state="usage_limited")
        self.assertFalse(ag.eligible(j))


class TestState3Q(unittest.TestCase):
    """状態3-Q（usage_limited の独立サブ分類. §3.1・§5.9）."""

    def test_usage_limited_is_state3q(self):
        j = job("T", "B3", t2_min=5, t3_min=6, turn_status="failed",
                exec_failed=True, terminal_state="usage_limited")
        cls, flags = ag.classify(j)
        self.assertEqual(cls, 3)
        self.assertTrue(flags["state3_q"])

    def test_usage_limited_takes_priority_over_other_rules(self):
        # §3.1 手順 (3): usage_limited の判定は状態3 の判定に優先する.
        # 結果が得られていても（T3 あり・exec_failed でなくても）3-Q.
        j = job("T", "B3", t2_min=5, t3_min=6,
                terminal_state="usage_limited")
        cls, flags = ag.classify(j)
        self.assertEqual(cls, 3)
        self.assertTrue(flags["state3_q"])

    def test_plain_failure_is_state3_not_q(self):
        j = job("T", "B3", t2_min=5, t3_min=6, turn_status="failed",
                exec_failed=True, terminal_state="failed")
        cls, flags = ag.classify(j)
        self.assertEqual(cls, 3)
        self.assertFalse(flags["state3_q"])

    def test_legacy_record_without_field_is_not_q(self):
        # terminal_state を持たない既存レコードは 3-Q に分類しない
        j = job("T", "B3", t2_min=5, t3_min=6, turn_status="failed",
                exec_failed=True)
        self.assertNotIn("terminal_state", j)
        cls, flags = ag.classify(j)
        self.assertEqual(cls, 3)
        self.assertFalse(flags["state3_q"])

    def test_failure_precedes_cancel_per_protocol_order(self):
        # §3.1 の決定手順: (3) 失敗の判定が (4) キャンセルに先行する
        j = job("T", "B3", t2_min=5, exec_failed=True, cancelled=True,
                turn_status="failed")
        cls, _flags = ag.classify(j)
        self.assertEqual(cls, 3)

    def test_state3q_counted_within_state3(self):
        jobs = [job("T", "B3", t2_min=5, t3_min=6,
                    turn_status="failed", exec_failed=True,
                    terminal_state="usage_limited"),
                job("T", "B3", t2_min=5, t3_min=6,
                    turn_status="failed", exec_failed=True,
                    terminal_state="failed", trial=2),
                job("T", "B3", t2_min=5, t3_min=6, trial=3)]
        c = ag.aggregate(jobs)["classification"]
        self.assertEqual(c["state3_exec_failed"], 2)
        self.assertEqual(c["state3q_within_state3"], 1)
        self.assertEqual(c["state1_recovered"], 1)


class TestEdgeCaseConsistency(unittest.TestCase):
    """端ケース: 検証失敗形式（turn completed + exec_failed）で T3 が
    無く観測が τ まで届いたレコードは, 分類（状態3）と主 estimand への
    算入が食い違ってはならない（2026-12-12 修正）."""

    def test_execfail_unrecovered_is_state3_and_ineligible(self):
        j = job("T", "B2B", t2_min=5, t3_min=None, exec_failed=True)
        cls, _flags = ag.classify(j)
        self.assertEqual(cls, 3)
        self.assertFalse(ag.eligible(j))
        # restricted_minutes 単体では capped_at_tau を返す形だが,
        # 適格でないため集計のセルには入らない（cell_values は
        # eligible でゲートする）. ここでは不整合の両側を固定する.
        v, kind = ag.restricted_minutes(j)
        self.assertEqual(kind, "capped_at_tau")
        self.assertAlmostEqual(v, 30.0)


if __name__ == "__main__":
    unittest.main()

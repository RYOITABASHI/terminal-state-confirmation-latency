#!/usr/bin/env python3
"""感度ランのレジストリ生成器とドライバの単体テスト.

FakeBackend + FakeClock のみで決定的に検証する（実デーモン・実 LLM
試行・共用クォータには一切触れない）. 期待値は手計算の既知の答え.

実行: python3 -m unittest test_sensitivity_run -v （drills/ で）
"""
import json, os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common_harness as ch  # noqa: E402
import quota_driver as qd  # noqa: E402
import sensitivity_registry_gen as srg  # noqa: E402
import sensitivity_run_driver as srd  # noqa: E402
import make_report_assets as mra  # noqa: E402

REPO = os.path.dirname(HERE)
BASE = 1_800_000_000.0
PROBE_OK = {"turn_status": "completed", "terminal_state": "completed",
            "output_nonempty": True}
PROBE_UL = {"turn_status": "failed", "terminal_state": "usage_limited",
            "output_nonempty": False}


# ------------------------------------------------------------ レジストリ
class RegistryGenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = srg.generate(REPO, "2026-12-12T00:00:00+09:00")

    def test_composition(self):
        slots = self.registry["slots"]
        self.assertEqual(len(slots), 24)
        self.assertTrue(all(s["condition"] == "B2B" for s in slots))
        self.assertTrue(all(s["delta_sec"] == 5 for s in slots))
        pairs = {(s["task_id"], s["rep"]) for s in slots}
        self.assertEqual(len(pairs), 24)
        self.assertEqual(self.registry["registry_id"],
                         "expb-sens-20261212")
        self.assertEqual(self.registry["seed"]["value"], 20261214)

    def test_phase_half_intervals(self):
        by_task = {}
        for s in self.registry["slots"]:
            by_task.setdefault(s["task_id"], []).append(
                s["phase_offset_min"] * 60.0)
        self.assertEqual(len(by_task), 12)
        for tid, secs in by_task.items():
            lo, hi = sorted(secs)
            self.assertTrue(0.0 <= lo < 2.5, (tid, secs))
            self.assertTrue(2.5 <= hi < 5.0, (tid, secs))

    def test_wave_structure(self):
        slots = sorted(self.registry["slots"],
                       key=lambda s: s["execution_index"])
        self.assertEqual([s["execution_index"] for s in slots],
                         list(range(1, 25)))
        self.assertTrue(all(s["rep"] == 1 for s in slots[:12]))
        self.assertTrue(all(s["rep"] == 2 for s in slots[12:]))
        self.assertTrue(all(s["wave"] == s["rep"] for s in slots))

    def test_deterministic_regeneration(self):
        regen = srg.generate(REPO, "2026-12-12T00:00:00+09:00")
        self.assertEqual(srg.serialize(regen),
                         srg.serialize(self.registry))
        self.assertEqual(srg.canonical_sha256(regen),
                         srg.canonical_sha256(self.registry))

    def test_verify_all_passed(self):
        result = srg.verify(self.registry, REPO)
        self.assertTrue(result["all_passed"], result)
        # 入力レジストリ r2 の正規形ハッシュは既知値と一致する
        self.assertEqual(
            result["source_registry_canonical_sha256"],
            "6aab7368396e70e4cbfa4c870bcde8e1e5b682c04a267e93487f51"
            "33a4a04f8a")

    def test_generated_file_matches(self):
        path = os.path.join(
            REPO, "hidden",
            "experiment-b-sensitivity-registry-20261212.json")
        if not os.path.exists(path):
            self.skipTest("registry file not generated yet")
        with open(path, encoding="utf-8") as fh:
            on_disk = json.load(fh)
        result = srg.verify(on_disk, REPO)
        self.assertTrue(result["all_passed"], result)


# ------------------------------------------------------------ 尾部規則
def make_runner(backend, clock, phase=2.0, obs_limit=3600.0):
    return srd.SensitivityB2Runner(
        backend, clock=clock, poll_interval_sec=5.0, arm_label="B2B",
        phase_offset_sec=phase, timeout_sec=1200.0,
        obs_limit_sec=obs_limit)


class TailRuleTests(unittest.TestCase):
    def test_grid_exactness_and_tail_cutoff(self):
        clock = ch.FakeClock(BASE)
        backend = ch.FakeBackend(clock, [
            {"delay_sec": 100, "outcome": "completed"}])
        runner = make_runner(backend, clock)
        rec = runner.run({"task_id": "T-01"}, trial=1)
        # T2 = BASE+100, 検知は最初のグリッド点 BASE+102 (k=20)
        self.assertEqual(rec["t2"], BASE + 100)
        self.assertEqual(rec["t3"], BASE + 102)
        # 尾部: T2+900 = BASE+1000 を超えた最初のグリッド点は
        # BASE+1002 (k=200). 照会は k=0..200 の 201 件で打ち切り
        log = runner.poll_log
        self.assertEqual(len(log), 201)
        for k, e in enumerate(log):
            self.assertEqual(e["scheduled"], BASE + 2.0 + 5.0 * k)
            self.assertEqual(e["started"], e["scheduled"])
        self.assertEqual(log[-1]["scheduled"], BASE + 1002)
        # 検知後も照会が続いている（基礎ログの要件）
        self.assertTrue(any(
            e["observed_terminal"] for e in log[21:]))

    def test_tail_rule_shortens_vs_record_until_limit(self):
        clock = ch.FakeClock(BASE)
        backend = ch.FakeBackend(clock, [
            {"delay_sec": 100, "outcome": "completed"}])
        runner = ch.B2Runner(
            backend, clock=clock, poll_interval_sec=5.0,
            arm_label="B2B", phase_offset_sec=2.0,
            record_until_limit=True, timeout_sec=1200.0,
            obs_limit_sec=3600.0)
        runner.run({"task_id": "T-01"}, trial=1)
        # 尾部規則なしでは観測上限まで: sched <= BASE+3600 の
        # k=0..719 の 720 件
        self.assertEqual(len(runner.poll_log), 720)

    def test_never_terminal_polls_until_limit(self):
        clock = ch.FakeClock(BASE)
        backend = ch.FakeBackend(clock, [
            {"delay_sec": 0, "outcome": "never"}])
        runner = make_runner(backend, clock, phase=0.0)
        rec = runner.run({"task_id": "T-01"}, trial=1)
        self.assertIsNone(rec["t3"])
        # sched = BASE + 5k <= BASE+3600 → k=0..720 の 721 件
        self.assertEqual(len(runner.poll_log), 721)
        self.assertEqual(runner.poll_log[-1]["scheduled"],
                         BASE + 3600)

    def test_thinning_keeps_n_for_all_deltas(self):
        delays = [30, 95, 210, 420, 700, 880]
        phases = [0.5, 1.5, 2.5, 3.5, 4.5, 0.25]
        records, poll_entries = [], []
        for i, (delay, phase) in enumerate(zip(delays, phases)):
            clock = ch.FakeClock(BASE + i * 100000.0)
            backend = ch.FakeBackend(clock, [
                {"delay_sec": delay, "outcome": "completed"}])
            runner = make_runner(backend, clock, phase=phase)
            rec = runner.run({"task_id": f"T-{i + 1:02d}"}, trial=1)
            # FakeBackend はインスタンスごとに job_id が fake-0001 に
            # なるため、間引き導出の突合用に一意な id へ付け替える
            jid = f"fake-job-{i}"
            rec["job_id"] = jid
            for e in runner.poll_log:
                e["job_id"] = jid
            records.append(rec)
            poll_entries.extend(runner.poll_log)
        out = mra._thinned_latencies(
            records, poll_entries, [10, 30, 60, 120, 300, 600, 900])
        for d in (10, 30, 60, 120, 300, 600, 900):
            self.assertIn(d, out)
            self.assertEqual(out[d]["n_jobs"], 6, (d, out[d]))
            self.assertTrue(0.0 <= out[d]["median_sec"] < d + 5.0,
                            (d, out[d]))


# ------------------------------------------------------------ ドライバ再開
def fake_record(slot, terminal_state="completed"):
    return {"job_id": f"fake-{slot['slot_id']}", "task_id": slot["task_id"],
            "arm": "B2B", "trial": slot["rep"], "t1": BASE,
            "t2": BASE + 60.0, "t3": BASE + 65.0,
            "turn_status": "completed" if terminal_state == "completed"
            else "failed",
            "terminal_state": terminal_state, "interrupted": False,
            "cancelled": False,
            "exec_failed": terminal_state == "failed",
            "exec_count": 1, "obs_end": BASE + 3600.0,
            "observed_until": None}


class DriverResumeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out_dir = self.tmp.name
        self.registry_path = os.path.join(
            REPO, "hidden",
            "experiment-b-sensitivity-registry-20261212.json")
        with open(self.registry_path, encoding="utf-8") as fh:
            self.registry = json.load(fh)
        self.ordered = sorted(self.registry["slots"],
                              key=lambda s: s["execution_index"])
        self.sink = ch.RecordSink(
            os.path.join(self.out_dir, "records.jsonl"))

    def tearDown(self):
        self.tmp.cleanup()

    def make_driver(self, clock):
        return qd.QuotaDriver(
            clock=clock,
            event_sink=qd.jsonl_event_sink(
                os.path.join(self.out_dir, "quota-events.jsonl")),
            probe_interval_sec=1800.0)

    def test_interruption_and_resume_no_duplicates(self):
        calls = {"n": 0}

        def run_slot_fail_at_6(slot):
            calls["n"] += 1
            if calls["n"] == 6:
                raise RuntimeError("simulated infrastructure failure")
            rec = fake_record(slot)
            self.sink.write(rec)
            return rec

        with self.assertRaises(RuntimeError):
            srd.drive(None, self.registry_path, REPO, self.out_dir,
                      "expb-sens-20261212", run_slot=run_slot_fail_at_6,
                      run_probe=lambda: PROBE_OK,
                      quota_driver=self.make_driver(ch.FakeClock(BASE)))
        done = srd.read_completed(
            os.path.join(self.out_dir, "records.jsonl"))
        self.assertEqual(len(done), 5)

        seen = []

        def run_slot_ok(slot):
            seen.append(slot["slot_id"])
            rec = fake_record(slot)
            self.sink.write(rec)
            return rec

        manifest = srd.drive(
            None, self.registry_path, REPO, self.out_dir,
            "expb-sens-20261212", run_slot=run_slot_ok,
            run_probe=lambda: PROBE_OK,
            quota_driver=self.make_driver(ch.FakeClock(BASE)))
        # 再開は未実施の19スロットだけを駆動する
        self.assertEqual(len(seen), 19)
        self.assertEqual(set(seen),
                         {s["slot_id"] for s in self.ordered[5:]})
        self.assertEqual(manifest["status"], "completed")
        self.assertEqual(len(manifest["slots_submitted"]), 24)
        self.assertEqual(manifest["unsubmitted_count"], 0)
        done = srd.read_completed(
            os.path.join(self.out_dir, "records.jsonl"))
        self.assertEqual(len(done), 24)
        self.assertEqual(len(set(done)), 24)  # 重複なし
        segments = manifest["sensitivity_run"]["segments"]
        self.assertEqual(len(segments), 2)
        self.assertEqual(segments[1]["completed_before"], 5)
        # 3回目の起動は何もしない（既存 manifest を返す）
        again = srd.drive(
            None, self.registry_path, REPO, self.out_dir,
            "expb-sens-20261212", run_slot=run_slot_ok,
            run_probe=lambda: PROBE_OK,
            quota_driver=self.make_driver(ch.FakeClock(BASE)))
        self.assertEqual(again["status"], "completed")
        self.assertEqual(len(seen), 19)

    def test_quota_stop_and_resume_within_run(self):
        probes = [PROBE_OK, PROBE_UL, PROBE_OK]

        def run_probe():
            return probes.pop(0) if probes else PROBE_OK

        third = self.ordered[2]["slot_id"]

        def run_slot(slot):
            ts = "usage_limited" if slot["slot_id"] == third \
                else "completed"
            rec = fake_record(slot, terminal_state=ts)
            self.sink.write(rec)
            return rec

        clock = ch.FakeClock(BASE)
        manifest = srd.drive(
            None, self.registry_path, REPO, self.out_dir,
            "expb-sens-20261212", run_slot=run_slot,
            run_probe=run_probe, quota_driver=self.make_driver(clock))
        self.assertEqual(manifest["status"], "completed")
        self.assertEqual(len(manifest["slots_submitted"]), 24)
        self.assertEqual(len(manifest["stops"]), 1)
        stop = manifest["stops"][0]
        self.assertEqual(stop["trigger"], "usage_limited")
        self.assertEqual(
            [p["classification"] for p in stop["probes"]],
            ["quota_exhausted", "recovered"])
        # 待機は probe 間隔 1800秒 × 2回 = 3600秒（FakeClock の前進）
        self.assertEqual(manifest["total_wait_sec"], 3600.0)


if __name__ == "__main__":
    unittest.main()

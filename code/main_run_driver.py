#!/usr/bin/env python3
"""実験B 本計測の駆動本体.

プロトコル v3（R7 反映済み）・レジストリ r2・著者決定
（protocol/decision-execution-approval-20261212.md）に基づく本計測の
駆動本体. 実行制御は drills/quota_driver.py の QuotaDriver（§5.9）に
委ね, 本モジュールは次の実行段階の作業を担う:

  - ラン専用ディレクトリへの隔離デーモン起動（本番未接続）
  - レジストリ r2 の読み込みと execution_index 順のスロット列の構築
  - レコード・照会ログ・クォータ台帳の保全（出力先へ逐次追記）
  - run manifest の拡張項目の記録:
      * A8 の実施事項: 時刻源・分解能
      * B3 常駐費用の計測（確定文案1〜3, 実施計画 2026-12-12 追記）:
        デーモンプロセスの CPU 時間増分（/proc/<pid>/stat の
        utime+stime）と RSS の10秒間隔サンプル（中央値・最大値）.
        モニタ自体の CPU は計測対象外. app-server の PID は境界外の
        確認のため記録するが CPU は合算しない
      * 固定版コードとレジストリの SHA-256, A10 最終確認への参照
  - manifest スナップショットの定期保存（監視・回収用）

異常時の扱い: QuotaDriver の範囲外の例外（基盤障害等）では, 一次記録を
保全し, 障害を manifest とステータスファイルに記録して終了する.
デーモンは診断のため停止せず残す（その旨を記録する）. 正常終了・
§5.9 打ち切りの場合はデーモンを停止する（計測期間はデーモン起動から
全スロット完了後の停止まで）.
"""
import argparse, hashlib, json, os, statistics, sys, threading, time
import traceback
from datetime import datetime, timezone, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common_harness as ch  # noqa: E402
import quota_driver as qd  # noqa: E402

DRIVER_BODY_VERSION = "main_run_driver-20261212-1"
JST = timezone(timedelta(hours=9))
MONITOR_INTERVAL_SEC = 10.0
SNAPSHOT_INTERVAL_SEC = 20.0


def sha256_of(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def iso_jst(epoch):
    return datetime.fromtimestamp(epoch, JST).isoformat()


def read_proc_cpu_rss(pid):
    """対象プロセスの (CPU 秒 [utime+stime], RSS MB) を返す."""
    with open(f"/proc/{pid}/stat", "rb") as fh:
        raw = fh.read().decode("utf-8", "replace")
    # comm は括弧内（空白・括弧を含み得る）ため最後の ')' 以降で分割する
    rest = raw[raw.rfind(")") + 2:].split()
    utime_ticks = int(rest[11])   # field 14 (1-indexed) -> rest[11]
    stime_ticks = int(rest[12])   # field 15
    clk = os.sysconf("SC_CLK_TCK")
    cpu_sec = (utime_ticks + stime_ticks) / float(clk)
    rss_mb = None
    with open(f"/proc/{pid}/status", encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("VmRSS:"):
                rss_mb = int(line.split()[1]) / 1024.0
                break
    return cpu_sec, rss_mb


class StandingCostMonitor(threading.Thread):
    """B3 常駐費用モニタ（確定文案3）. デーモンプロセスの CPU と RSS を
    10秒間隔でサンプルし, JSONL へ追記する. モニタ自体の CPU は計測
    対象外. 失敗は記録して継続し, プロセス消滅で終了する."""

    def __init__(self, pid, samples_path):
        super().__init__(daemon=True, name="b3-cost-monitor")
        self.pid = pid
        self.samples_path = samples_path
        self.stop_flag = threading.Event()
        self.samples = []          # (at, cpu_sec, rss_mb)
        self.errors = []
        self.cpu_start = None
        self.cpu_end = None

    def _sample(self):
        at = time.time()
        cpu_sec, rss_mb = read_proc_cpu_rss(self.pid)
        self.samples.append((at, cpu_sec, rss_mb))
        with open(self.samples_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(
                {"at": at, "at_jst": iso_jst(at), "cpu_sec": cpu_sec,
                 "rss_mb": rss_mb}, ensure_ascii=False) + "\n")
        return cpu_sec

    def run(self):
        try:
            self.cpu_start = self._sample()
        except Exception as e:  # 初回サンプルの失敗も記録して継続する
            self.errors.append({"at": time.time(),
                                "phase": "initial", "error": repr(e)})
        while not self.stop_flag.wait(MONITOR_INTERVAL_SEC):
            try:
                self.cpu_end = self._sample()
            except FileNotFoundError as e:
                self.errors.append({"at": time.time(),
                                    "phase": "sampling",
                                    "error": f"process gone: {e}"})
                break
            except Exception as e:
                self.errors.append({"at": time.time(),
                                    "phase": "sampling", "error": repr(e)})

    def summary(self):
        rss = [s[2] for s in self.samples if s[2] is not None]
        cpu_end = self.cpu_end
        if cpu_end is None and self.samples:
            cpu_end = self.samples[-1][1]
        return {
            "boundary": "ACL daemon process only (controller/store/"
                        "control socket + receiver stand-in threads, "
                        "combined; app-server excluded)",
            "daemon_pid": self.pid,
            "sample_interval_sec": MONITOR_INTERVAL_SEC,
            "n_samples": len(self.samples),
            "cpu_start_sec": self.cpu_start,
            "cpu_end_sec": cpu_end,
            "cpu_delta_sec": (None if self.cpu_start is None
                              or cpu_end is None
                              else cpu_end - self.cpu_start),
            "rss_median_mb": (statistics.median(rss) if rss else None),
            "rss_max_mb": (max(rss) if rss else None),
            "monitor_cpu_excluded": True,
            "monitor_errors": self.errors,
        }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=os.path.expanduser(
        "[MASKED]"))
    ap.add_argument("--registry", default=None)
    ap.add_argument("--run-name", default="expb-main-20261212")
    ap.add_argument("--out-dir", default=None)
    args = ap.parse_args(argv)
    repo = os.path.abspath(args.repo)
    registry_path = args.registry or os.path.join(
        repo, "hidden", "experiment-b-registry-v3-20261211-r2.json")
    out_dir = args.out_dir or os.path.join(
        repo, "hidden", "experiment-b-main-run-20261212")
    os.makedirs(out_dir, exist_ok=True)

    manifest_path = os.path.join(out_dir, "run-manifest.json")
    status_path = os.path.join(out_dir, "driver-status.json")
    records_path = os.path.join(out_dir, "records.jsonl")
    poll_path = os.path.join(out_dir, "poll-log.jsonl")
    events_path = os.path.join(out_dir, "quota-events.jsonl")
    samples_path = os.path.join(out_dir, "monitor-samples.jsonl")

    with open(registry_path, encoding="utf-8") as fh:
        registry = json.load(fh)
    tasks_by_id = {t["task_id"]: t for t in registry["tasks"]}
    slots = registry["slots"]

    started_epoch = time.time()
    ext = {
        "driver_body": DRIVER_BODY_VERSION,
        "run_name": args.run_name,
        "driver_pid": os.getpid(),
        "started_at_epoch": started_epoch,
        "started_at_jst": iso_jst(started_epoch),
        "registry_id": registry["registry_id"],
        "registry_file": os.path.relpath(registry_path, repo),
        "registry_file_sha256": sha256_of(registry_path),
        "registry_canonical_sha256":
            "6aab7368396e70e4cbfa4c870bcde8e1e5b682c04a267e93487f5133a4a04f8a",
        "n_slots": len(slots),
        "code_sha256": {
            "drills/main_run_driver.py": sha256_of(os.path.join(
                HERE, "main_run_driver.py")),
            "drills/quota_driver.py": sha256_of(os.path.join(
                HERE, "quota_driver.py")),
            "drills/common_harness.py": sha256_of(os.path.join(
                HERE, "common_harness.py")),
            "drills/aggregate.py": sha256_of(os.path.join(
                HERE, "aggregate.py")),
            "drills/analyze_v3.py": sha256_of(os.path.join(
                HERE, "analyze_v3.py")),
        },
        # A8 の実施事項: 時刻源・分解能の記録
        "clock": {
            "source": "time.time() (common_harness.RealClock) for "
                      "driver/runners; all T1/T3 are harness-side "
                      "readings of this clock",
            "epoch": "Unix epoch seconds (float)",
            "clock_getres_sec": time.clock_getres(time.CLOCK_REALTIME),
            "t2_source": "rollout task_complete timestamp (ISO 8601) "
                         "via AclBackend.extract_t2, matched by "
                         "thread_id/turn_id",
            "host_timezone": "JST (UTC+9) for recorded ISO strings; "
                             "epoch values are timezone-free",
        },
        "a10_final_confirmation":
            "protocol/a10-final-confirmation-20261212.md",
        "approval": "protocol/decision-execution-approval-20261212.md",
        "daemon": None,
        "b3_standing_cost": None,
        "driver_error": None,
        "daemon_left_running": False,
    }

    def write_status(**fields):
        st = {"run_name": args.run_name, "driver_pid": os.getpid(),
              "updated_at": time.time(),
              "updated_at_jst": iso_jst(time.time())}
        st.update(fields)
        tmp = status_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(st, fh, ensure_ascii=False, indent=1, default=str)
        os.replace(tmp, status_path)

    backend = ch.AclBackend(args.run_name)
    monitor = None
    driver = None
    snapshot_stop = threading.Event()

    def snapshot_loop():
        while not snapshot_stop.wait(SNAPSHOT_INTERVAL_SEC):
            if driver is not None and driver.manifest is not None:
                write_snapshot()

    def write_snapshot(final=False):
        if driver is None or driver.manifest is None:
            return
        merged = dict(driver.manifest)
        if monitor is not None:
            ext["b3_standing_cost"] = monitor.summary()
        ext["snapshot_final"] = final
        ext["snapshot_at"] = time.time()
        ext["snapshot_at_jst"] = iso_jst(time.time())
        merged["main_run"] = ext
        tmp = manifest_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(merged, fh, ensure_ascii=False, indent=1,
                      default=str)
        os.replace(tmp, manifest_path)

    exit_code = 0
    try:
        backend.start()
        daemon_pid = backend.env.proc.pid
        try:
            appserver_pid = backend.env.appserver_pid()
        except Exception:
            appserver_pid = None
        ext["daemon"] = {
            "run_dir": backend.env.dir,
            "pid": daemon_pid,
            "appserver_pid": appserver_pid,
            "appserver_note": "recorded for boundary confirmation only; "
                              "its CPU is NOT included (確定文案1・3)",
            "db": backend.env.db,
            "control_sock": backend.env.csock,
        }
        monitor = StandingCostMonitor(daemon_pid, samples_path)
        monitor.start()

        sink = ch.RecordSink(records_path)

        def poll_sink(entry):
            with open(poll_path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, ensure_ascii=False) + "\n")

        run_slot = qd.make_acl_run_slot(
            backend, tasks_by_id, repo, sink=sink,
            poll_log_sink=poll_sink)
        run_probe = qd.make_acl_probe(backend)
        driver = qd.QuotaDriver(
            event_sink=qd.jsonl_event_sink(events_path))
        snap_thread = threading.Thread(target=snapshot_loop, daemon=True,
                                       name="manifest-snapshot")
        snap_thread.start()
        write_status(state="running")
        manifest = driver.run(slots, run_slot, run_probe)
        snapshot_stop.set()
        if manifest["status"] in ("completed", "aborted"):
            # 正常終了・§5.9 打ち切り: 計測期間の終端として停止する
            if monitor is not None:
                monitor.stop_flag.set()
                monitor.join(timeout=15)
            backend.stop()
            ext["daemon_stopped_at"] = time.time()
            ext["daemon_stopped_at_jst"] = iso_jst(time.time())
        write_snapshot(final=True)
        write_status(state=manifest["status"],
                     submitted=len(manifest["slots_submitted"]),
                     unsubmitted=manifest["unsubmitted_count"])
    except Exception:
        exit_code = 1
        ext["driver_error"] = traceback.format_exc()
        ext["daemon_left_running"] = True
        snapshot_stop.set()
        if monitor is not None:
            monitor.stop_flag.set()
            monitor.join(timeout=15)
        try:
            write_snapshot(final=True)
        except Exception:
            pass
        write_status(state="driver_error",
                     error="see run-manifest.json main_run.driver_error "
                           "and driver.log; daemon left running for "
                           "diagnosis")
        traceback.print_exc()
    return exit_code


if __name__ == "__main__":
    sys.exit(main())

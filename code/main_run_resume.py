#!/usr/bin/env python3
"""実験B 本計測の再開ドライバ（基盤障害による中断からの回収専用）.

2026-12-12 の VM 再起動（リプレース）で駆動プロセスを喪失した本計測
（ラン名 expb-main-20261212）について, records.jsonl に確定済みの
スロットを完了集合とし, 未実施スロットだけを無変更の計測経路
（quota_driver.QuotaDriver ＋ common_harness のランナー）で駆動する.
判定根拠と設計は protocol/experiment-b-main-run-log-20261212.md §7.

設計上の要点:
  - 出力 JSONL（records / poll-log / quota-events / monitor-samples）は
    追記モードで同一ファイルへ継続する（RecordSink は追記専用）.
  - run-manifest.json はセグメント1（中断前）の内容を保全コピーに
    残した上で, 全セグメントを統合した manifest として維持する.
  - 隔離デーモンは新しいラン専用ディレクトリで起動し, セグメント1の
    デーモン DB（孤児ジョブを含む）とは分離する.
  - 本スクリプトの再起動は冪等である: 確定済みレコードのあるスロット
    は常にスキップされる. 多重起動はロックファイルで防ぐ.
"""
import argparse, json, os, statistics, sys, threading, time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common_harness as ch  # noqa: E402
import quota_driver as qd  # noqa: E402
import main_run_driver as mrd  # noqa: E402

RESUME_BODY_VERSION = "main_run_resume-20261212-1"
SNAPSHOT_INTERVAL_SEC = 20.0


def slot_id_of_record(rec):
    return f"EB-{rec['task_id']}-{rec['arm']}-R{rec['trial']}"


def read_completed(records_path):
    done = []
    if os.path.exists(records_path):
        with open(records_path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    done.append(slot_id_of_record(json.loads(line)))
    return done


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=os.path.expanduser(
        "[MASKED]"))
    ap.add_argument("--registry", default=None)
    ap.add_argument("--run-name", default="expb-main-20261212")
    ap.add_argument("--backend-run-name",
                    default="expb-main-20261212-r1")
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--segment", type=int, default=2)
    ap.add_argument("--check-only", action="store_true")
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
    lock_path = os.path.join(out_dir, "resume.lock")

    with open(registry_path, encoding="utf-8") as fh:
        registry = json.load(fh)
    tasks_by_id = {t["task_id"]: t for t in registry["tasks"]}
    ordered = sorted(registry["slots"],
                     key=lambda s: s["execution_index"])
    completed_ids = read_completed(records_path)
    completed_set = set(completed_ids)
    remaining = [s for s in ordered
                 if s["slot_id"] not in completed_set]
    print(f"completed={len(completed_ids)} remaining={len(remaining)} "
          f"first_remaining="
          f"{remaining[0]['slot_id'] if remaining else None}")
    if args.check_only:
        return 0
    if not remaining:
        print("nothing to resume")
        return 0

    # ---- 多重起動ガード
    if os.path.exists(lock_path):
        try:
            with open(lock_path, encoding="utf-8") as fh:
                holder = int(fh.read().strip())
            os.kill(holder, 0)
            print(f"resume already running (pid {holder}); exit")
            return 2
        except (ValueError, ProcessLookupError, PermissionError):
            pass  # 死んだホルダのロックは引き継ぐ
    with open(lock_path, "w", encoding="utf-8") as fh:
        fh.write(str(os.getpid()))

    # ---- セグメント1 manifest の保全コピー
    with open(manifest_path, encoding="utf-8") as fh:
        seg_prev = json.load(fh)
    if args.segment == 2:
        preserve_path = os.path.join(out_dir,
                                     "run-manifest-segment1.json")
    else:
        preserve_path = os.path.join(
            out_dir, f"run-manifest-before-segment{args.segment}.json")
    if not os.path.exists(preserve_path):
        with open(preserve_path, "w", encoding="utf-8") as fh:
            json.dump(seg_prev, fh, ensure_ascii=False, indent=1,
                      default=str)

    prev_ext = seg_prev.get("main_run") or {}
    prev_submitted = list(seg_prev.get("slots_submitted") or [])
    prev_events = list(seg_prev.get("events") or [])
    prev_stops = list(seg_prev.get("stops") or [])
    prev_waits = list(seg_prev.get("waits") or [])
    prev_wait = float(seg_prev.get("total_wait_sec") or 0.0)
    prev_b3 = prev_ext.get("b3_standing_cost")

    segments = prev_ext.get("segments")
    if not segments:
        segments = [{
            "segment": 1,
            "driver_pid": prev_ext.get("driver_pid"),
            "started_at_jst": prev_ext.get("started_at_jst"),
            "daemon": prev_ext.get("daemon"),
            "b3_standing_cost": prev_b3,
            "note": "interrupted by VM reboot 2026-12-12 (run log §6)",
        }]
    seg_info = {
        "segment": args.segment,
        "resume_body": RESUME_BODY_VERSION,
        "resume_body_sha256": mrd.sha256_of(os.path.abspath(__file__)),
        "driver_pid": os.getpid(),
        "started_at_epoch": time.time(),
        "started_at_jst": mrd.iso_jst(time.time()),
        "backend_run_name": args.backend_run_name,
        "completed_before": len(prev_submitted),
        "remaining_at_start": len(remaining),
        "daemon": None,
        "b3_standing_cost": None,
        "driver_error": None,
    }
    segments = segments + [seg_info]

    ext = dict(prev_ext)
    ext["segments"] = segments
    ext["resumed"] = True
    ext["current_segment"] = args.segment

    resume_event = {
        "kind": "run_resumed", "at": time.time(),
        "segment": args.segment,
        "completed_slots": len(prev_submitted),
        "remaining_slots": len(remaining),
        "reason": "infrastructure interruption (VM reboot); "
                  "see run log sections 6-7",
        "backend_run_name": args.backend_run_name,
    }
    with open(events_path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(resume_event, ensure_ascii=False) + "\n")

    def combined_b3(monitor):
        seg2 = monitor.summary() if monitor is not None else None
        seg_info["b3_standing_cost"] = seg2
        rss = []
        n = 0
        if os.path.exists(samples_path):
            with open(samples_path, encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    n += 1
                    try:
                        v = json.loads(line).get("rss_mb")
                    except Exception:
                        v = None
                    if v is not None:
                        rss.append(v)
        cpu = None
        parts = []
        if prev_b3 and prev_b3.get("cpu_delta_sec") is not None:
            parts.append(prev_b3["cpu_delta_sec"])
        if seg2 and seg2.get("cpu_delta_sec") is not None:
            parts.append(seg2["cpu_delta_sec"])
        if parts:
            cpu = sum(parts)
        pids = []
        if prev_b3 and prev_b3.get("daemon_pid") is not None:
            pids.append(prev_b3["daemon_pid"])
        if seg2 and seg2.get("daemon_pid") is not None:
            pids.append(seg2["daemon_pid"])
        return {
            "boundary": (prev_b3 or {}).get("boundary"),
            "daemon_pids": pids,
            "n_samples": n,
            "cpu_delta_sec": cpu,
            "rss_median_mb": (statistics.median(rss) if rss else None),
            "rss_max_mb": (max(rss) if rss else None),
            "monitor_cpu_excluded": True,
            "segments": [prev_b3, seg2],
            "note": "daemon process was replaced across the "
                    "interruption; cpu_delta_sec is the sum of "
                    "per-segment deltas, RSS statistics cover all "
                    "samples in monitor-samples.jsonl",
        }

    def write_status(**fields):
        st = {"run_name": args.run_name, "driver_pid": os.getpid(),
              "updated_at": time.time(),
              "updated_at_jst": mrd.iso_jst(time.time()),
              "resumed": True, "segment": args.segment}
        st.update(fields)
        tmp = status_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(st, fh, ensure_ascii=False, indent=1,
                      default=str)
        os.replace(tmp, status_path)

    backend = ch.AclBackend(args.backend_run_name)
    monitor = None
    driver = None
    snapshot_stop = threading.Event()

    def merged_manifest(final=False):
        dm = driver.manifest if driver is not None else {
            "status": None, "finished_at": None, "abort_reason": None,
            "slots_submitted": [], "slots_unsubmitted": [],
            "unsubmitted_count": 0, "stops": [], "waits": [],
            "events": []}
        m = dict(seg_prev)
        m["status"] = dm.get("status") or "running"
        m["finished_at"] = dm.get("finished_at")
        m["abort_reason"] = dm.get("abort_reason")
        m["slots_submitted"] = prev_submitted + list(
            dm.get("slots_submitted") or [])
        m["slots_unsubmitted"] = dm.get("slots_unsubmitted") or []
        m["unsubmitted_count"] = dm.get("unsubmitted_count") or 0
        m["stops"] = prev_stops + list(dm.get("stops") or [])
        m["waits"] = prev_waits + list(dm.get("waits") or [])
        cur_wait = dm.get("total_wait_sec")
        if not cur_wait and driver is not None:
            cur_wait = getattr(driver, "_cum_wait", 0.0)
        m["total_wait_sec"] = prev_wait + float(cur_wait or 0.0)
        m["events"] = prev_events + [resume_event] + list(
            dm.get("events") or [])
        if monitor is not None:
            ext["b3_standing_cost"] = combined_b3(monitor)
        ext["snapshot_final"] = final
        ext["snapshot_at"] = time.time()
        ext["snapshot_at_jst"] = mrd.iso_jst(time.time())
        m["main_run"] = ext
        return m

    def write_snapshot(final=False):
        if driver is None:
            return
        tmp = manifest_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(merged_manifest(final=final), fh,
                      ensure_ascii=False, indent=1, default=str)
        os.replace(tmp, manifest_path)

    def snapshot_loop():
        while not snapshot_stop.wait(SNAPSHOT_INTERVAL_SEC):
            if driver is not None and driver.manifest is not None:
                write_snapshot()

    exit_code = 0
    try:
        backend.start()
        daemon_pid = backend.env.proc.pid
        try:
            appserver_pid = backend.env.appserver_pid()
        except Exception:
            appserver_pid = None
        seg_info["daemon"] = {
            "run_dir": backend.env.dir,
            "pid": daemon_pid,
            "appserver_pid": appserver_pid,
            "db": backend.env.db,
            "control_sock": backend.env.csock,
        }
        monitor = mrd.StandingCostMonitor(daemon_pid, samples_path)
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
        snap_thread = threading.Thread(target=snapshot_loop,
                                       daemon=True,
                                       name="manifest-snapshot")
        snap_thread.start()
        write_status(state="running")
        driver.run(remaining, run_slot, run_probe)
        snapshot_stop.set()
        final = merged_manifest(final=True)
        if final["status"] in ("completed", "aborted"):
            if monitor is not None:
                monitor.stop_flag.set()
                monitor.join(timeout=15)
            backend.stop()
            seg_info["daemon_stopped_at"] = time.time()
            seg_info["daemon_stopped_at_jst"] = mrd.iso_jst(
                time.time())
        write_snapshot(final=True)
        write_status(state=final["status"],
                     submitted=len(final["slots_submitted"]),
                     unsubmitted=final["unsubmitted_count"])
    except Exception:
        exit_code = 1
        seg_info["driver_error"] = traceback.format_exc()
        snapshot_stop.set()
        if monitor is not None:
            monitor.stop_flag.set()
            monitor.join(timeout=15)
        try:
            write_snapshot(final=True)
        except Exception:
            pass
        write_status(state="driver_error",
                     error="see run-manifest.json segments driver_error "
                           "and resume-driver.log; daemon left running "
                           "for diagnosis")
        traceback.print_exc()
    finally:
        try:
            os.remove(lock_path)
        except OSError:
            pass
    return exit_code


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""実験B 感度ランの駆動本体.

設計正本: protocol/sensitivity-run-design-20261212.md §2.4・§2.6.
本計測ドライバ（main_run_driver.py）の構成（QuotaDriver ＋ ランナー
＋ 状態記録）を踏襲し, 差分は設計 §2.6 の4点のみ:

  (i)   対象レジストリは感度ラン専用（expb-sens-20261212, B2B のみ
        24スロット, Δ_base=5秒）
  (ii)  B2bRunner は検知後も照会を続け（record_until_limit 相当）,
        尾部規則で打ち切る: T2 + 900秒を超えた最初の基礎グリッド点
        の照会を記録した時点で当該スロットの照会を終える. ハード
        上限は観測上限（T1 + 60分）
  (iii) B3 常駐費用モニタは置かない
  (iv)  出力先は専用ディレクトリ
        [MASKED]

§5.9 のクォータ手続きは drills/quota_driver.py の QuotaDriver を
そのまま適用する（プローブ逐語・待機上限・サーキットブレーカは
本計測と同一）.

再開可能性（本計測の教訓）: 出力は追記継続型であり, 本ドライバは
再開を内蔵する. records.jsonl に確定済みのスロットを完了集合とし,
未実施スロットだけを新しいセグメントとして駆動する（main_run_
resume.py と同じ考え方）. グリッド原点・位相はスロット固有値
（レジストリ固定）であり, 再開時刻に依存する量は設計に無い.
多重起動はロックファイルで防ぐ. 起動は持続するセッションから
行うこと（cron の使い捨てセッションからは起動しない.
2026-12-12 実測の制約）.

異常時の扱い: QuotaDriver の範囲外の例外では一次記録を保全し,
障害を manifest とステータスファイルに記録して終了する（デーモン
は診断のため停止せず残す）. 正常終了・§5.9 打ち切りの場合は
デーモンを停止する.
"""
import argparse, json, os, sys, threading, time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common_harness as ch  # noqa: E402
import quota_driver as qd  # noqa: E402
import main_run_driver as mrd  # noqa: E402

DRIVER_BODY_VERSION = "sensitivity_run_driver-20261212-1"
RUN_NAME_DEFAULT = "expb-sens-20261212"
TAIL_SEC = 900.0
SNAPSHOT_INTERVAL_SEC = 20.0


# ---------------------------------------------------------------- ランナー
class SensitivityB2Runner(ch.B2Runner):
    """B2B 基礎ログ用ランナー: 検知後も照会を続け, 尾部規則で
    打ち切る（設計 §2.4）. poll_log のスキーマは B2Runner と同一.

    T2 のアンカーは終端を初めて観測した時点で取得する（ACL では
    rollout の task_complete 照合＝ extract_t2, それ以外では状態行
    の t2）. アンカーが最後まで得られない場合は観測上限まで照会を
    続ける（record_until_limit の素の挙動に帰着する）."""

    def __init__(self, backend, clock=None, tail_sec=TAIL_SEC, **kw):
        kw["record_until_limit"] = True
        super().__init__(backend, clock=clock, **kw)
        self.tail_sec = float(tail_sec)
        self.last_tail_anchor = None  # 検証・記録用（最後のスロット分）

    def _t2_anchor(self, handle, st):
        extract = getattr(self.backend, "extract_t2", None)
        if extract is not None:
            try:
                t2 = extract(handle)
            except Exception:
                t2 = None
            if t2 is not None:
                return t2
        if st is not None:
            return st.get("t2")
        return None

    def detect(self, handle, t1):
        if self.grid_origin is None:
            self.grid_origin = t1
        limit = t1 + (self.obs_limit_sec
                      if self.obs_limit_sec is not None
                      else self.timeout_sec)
        first_detected = None
        anchor = None
        k = 0
        while True:
            sched = (self.grid_origin + self.phase_offset_sec
                     + k * self.poll_interval_sec)
            if sched > limit:
                self.last_tail_anchor = anchor
                return first_detected
            self.clock.sleep(max(0.0, sched - self.clock.now()))
            started = self.clock.now()
            cpu0 = time.process_time()
            try:
                st = self.backend.status(handle)
                ok, failed = True, False
            except Exception:
                st, ok, failed = None, False, True
            cpu_sec = time.process_time() - cpu0
            responded = self.clock.now()
            observed = bool(st and st["state"] in ch.TERMINAL_STATES)
            self.poll_log.append({
                "job_id": handle["job_id"], "scheduled": sched,
                "started": started, "responded_at": responded,
                "response_ok": ok, "failed": failed,
                "observed_state": st["state"] if st else None,
                "observed_terminal": observed, "cpu_sec": cpu_sec})
            if observed:
                if first_detected is None:
                    # T3 は照会応答で終端状態を初めて認識した時刻
                    first_detected = responded
                if anchor is None:
                    anchor = self._t2_anchor(handle, st)
                # 尾部規則: T2 + tail_sec を超えた最初のグリッド点の
                # 照会を記録したら打ち切る
                if anchor is not None and sched > anchor + self.tail_sec:
                    self.last_tail_anchor = anchor
                    return first_detected
            k += 1


def make_sensitivity_run_slot(backend, tasks_by_id, repo_root, sink=None,
                              poll_log_sink=None):
    """感度ラン用 run_slot（qd.make_acl_run_slot の B2B 専用版）.
    prepare_slot_workdir で初期コピーを生成し, SensitivityB2Runner
    で投入する. 投入レベル拒否は SubmissionRejected に正規化する."""
    def run_slot(slot):
        if slot["condition"] != "B2B":
            raise ValueError(
                f"sensitivity run is B2B only: {slot['condition']}")
        task = tasks_by_id[slot["task_id"]]
        prep = ch.prepare_slot_workdir(slot, task, repo_root)
        runner = SensitivityB2Runner(
            backend, poll_interval_sec=slot["delta_sec"],
            arm_label="B2B",
            phase_offset_sec=slot["phase_offset_min"] * 60.0,
            timeout_sec=slot["timeout_min"] * 60.0,
            obs_limit_sec=slot["observation_limit_min"] * 60.0)
        try:
            rec = runner.run(
                {"task_id": slot["task_id"], "prompt": prep["instruction"],
                 "cwd": prep["workdir"]}, trial=slot["rep"])
        except qd.SubmissionRejected:
            raise
        except Exception as e:
            if qd.is_quota_rejection(e):
                raise qd.SubmissionRejected(str(e)) from e
            raise
        if sink is not None:
            sink.write(rec)
        if poll_log_sink is not None:
            for e in runner.poll_log:
                poll_log_sink(e)
        return rec
    return run_slot


# ---------------------------------------------------------------- 再開判定
def slot_id_of_record(rec):
    return f"ES-{rec['task_id']}-{rec['arm']}-R{rec['trial']}"


def read_completed(records_path):
    done = []
    if os.path.exists(records_path):
        with open(records_path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    done.append(slot_id_of_record(json.loads(line)))
    return done


def next_segment_info(out_dir, registry):
    """既存の出力から次のセグメント番号と完了／残スロットを返す."""
    records_path = os.path.join(out_dir, "records.jsonl")
    manifest_path = os.path.join(out_dir, "run-manifest.json")
    completed = read_completed(records_path)
    completed_set = set(completed)
    ordered = sorted(registry["slots"],
                     key=lambda s: s["execution_index"])
    remaining = [s for s in ordered
                 if s["slot_id"] not in completed_set]
    prev_segments = []
    if os.path.exists(manifest_path):
        with open(manifest_path, encoding="utf-8") as fh:
            prev = json.load(fh)
        prev_segments = (prev.get("sensitivity_run") or {}).get(
            "segments") or []
    segment = len(prev_segments) + 1 if (completed or prev_segments) else 1
    return {"segment": segment, "completed": completed,
            "remaining": remaining, "prev_segments": prev_segments}


# ---------------------------------------------------------------- 駆動本体
def drive(backend, registry_path, repo, out_dir, run_name,
          run_slot=None, run_probe=None, quota_driver=None,
          segment_backend_name=None):
    """レジストリを駆動する（再開内蔵）. backend は呼び出し側が
    起動済みのものを渡す（run_slot／run_probe を注入する場合は
    None でよい）. 戻り値: 統合 run manifest dict."""
    os.makedirs(out_dir, exist_ok=True)
    manifest_path = os.path.join(out_dir, "run-manifest.json")
    status_path = os.path.join(out_dir, "driver-status.json")
    records_path = os.path.join(out_dir, "records.jsonl")
    poll_path = os.path.join(out_dir, "poll-log.jsonl")
    events_path = os.path.join(out_dir, "quota-events.jsonl")
    lock_path = os.path.join(out_dir, "driver.lock")

    with open(registry_path, encoding="utf-8") as fh:
        registry = json.load(fh)
    tasks_by_id = {t["task_id"]: t for t in registry["tasks"]}

    info = next_segment_info(out_dir, registry)
    segment = info["segment"]
    remaining = info["remaining"]
    if not remaining and os.path.exists(manifest_path):
        with open(manifest_path, encoding="utf-8") as fh:
            return json.load(fh)

    # ---- 多重起動ガード
    if os.path.exists(lock_path):
        try:
            with open(lock_path, encoding="utf-8") as fh:
                holder = int(fh.read().strip())
            os.kill(holder, 0)
            raise RuntimeError(
                f"sensitivity driver already running (pid {holder})")
        except (ValueError, ProcessLookupError, PermissionError):
            pass  # 死んだホルダのロックは引き継ぐ
    with open(lock_path, "w", encoding="utf-8") as fh:
        fh.write(str(os.getpid()))

    # ---- 前セグメント manifest の保全と統合材料
    prev_manifest = None
    if os.path.exists(manifest_path):
        with open(manifest_path, encoding="utf-8") as fh:
            prev_manifest = json.load(fh)
        preserve_path = os.path.join(
            out_dir, f"run-manifest-before-segment{segment}.json")
        if not os.path.exists(preserve_path):
            with open(preserve_path, "w", encoding="utf-8") as fh:
                json.dump(prev_manifest, fh, ensure_ascii=False,
                          indent=1, default=str)
    prev_ext = (prev_manifest or {}).get("sensitivity_run") or {}
    prev_submitted = list((prev_manifest or {}).get(
        "slots_submitted") or [])
    prev_events = list((prev_manifest or {}).get("events") or [])
    prev_stops = list((prev_manifest or {}).get("stops") or [])
    prev_waits = list((prev_manifest or {}).get("waits") or [])
    prev_wait = float((prev_manifest or {}).get("total_wait_sec") or 0.0)

    seg_info = {
        "segment": segment,
        "driver_body": DRIVER_BODY_VERSION,
        "driver_body_sha256": mrd.sha256_of(os.path.abspath(__file__)),
        "driver_pid": os.getpid(),
        "started_at_epoch": time.time(),
        "started_at_jst": mrd.iso_jst(time.time()),
        "backend_run_name": segment_backend_name,
        "completed_before": len(prev_submitted),
        "remaining_at_start": len(remaining),
        "daemon": None,
        "driver_error": None,
    }
    segments = list(info["prev_segments"]) + [seg_info]

    import sensitivity_registry_gen as srg
    ext = {
        "driver_body": DRIVER_BODY_VERSION,
        "run_name": run_name,
        "registry_id": registry["registry_id"],
        "registry_file": os.path.relpath(registry_path, repo),
        "registry_file_sha256": mrd.sha256_of(registry_path),
        "registry_canonical_sha256": srg.canonical_sha256(registry),
        "design_ref": "protocol/sensitivity-run-design-20261212.md",
        "n_slots": len(registry["slots"]),
        "code_sha256": {
            "drills/sensitivity_run_driver.py": mrd.sha256_of(
                os.path.join(HERE, "sensitivity_run_driver.py")),
            "drills/sensitivity_registry_gen.py": mrd.sha256_of(
                os.path.join(HERE, "sensitivity_registry_gen.py")),
            "drills/quota_driver.py": mrd.sha256_of(
                os.path.join(HERE, "quota_driver.py")),
            "drills/common_harness.py": mrd.sha256_of(
                os.path.join(HERE, "common_harness.py")),
        },
        "clock": {
            "source": "time.time() (common_harness.RealClock) for "
                      "driver/runners; all T1/T3 are harness-side "
                      "readings of this clock",
            "epoch": "Unix epoch seconds (float)",
            "clock_getres_sec": time.clock_getres(
                time.CLOCK_REALTIME),
            "t2_source": "rollout task_complete timestamp (ISO 8601) "
                         "via AclBackend.extract_t2, matched by "
                         "thread_id/turn_id",
            "host_timezone": "JST (UTC+9) for recorded ISO strings; "
                             "epoch values are timezone-free",
        },
        "tail_rule": {
            "tail_sec": TAIL_SEC,
            "rule": "polling continues after detection and stops "
                    "after recording the first base-grid poll "
                    "scheduled later than T2 + 900s; hard cap is the "
                    "observation limit (T1 + 60min)",
        },
        "segments": segments,
        "current_segment": segment,
        "resumed": segment > 1,
        "daemon_left_running": False,
    }
    if segment > 1:
        resume_event = {
            "kind": "run_resumed", "at": time.time(),
            "segment": segment,
            "completed_slots": len(prev_submitted),
            "remaining_slots": len(remaining),
            "reason": "resume-aware driver re-launch; completed "
                      "slots are read from records.jsonl",
            "backend_run_name": segment_backend_name,
        }
        with open(events_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(resume_event, ensure_ascii=False)
                     + "\n")
    else:
        resume_event = None

    def write_status(**fields):
        st = {"run_name": run_name, "driver_pid": os.getpid(),
              "updated_at": time.time(),
              "updated_at_jst": mrd.iso_jst(time.time()),
              "segment": segment, "resumed": segment > 1}
        st.update(fields)
        tmp = status_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(st, fh, ensure_ascii=False, indent=1,
                      default=str)
        os.replace(tmp, status_path)

    driver = None
    snapshot_stop = threading.Event()

    def merged_manifest(final=False):
        dm = driver.manifest if (driver is not None
                                 and driver.manifest is not None) else {
            "status": None, "finished_at": None, "abort_reason": None,
            "slots_submitted": [], "slots_unsubmitted": [],
            "unsubmitted_count": 0, "stops": [], "waits": [],
            "events": []}
        m = dict(dm)
        m["status"] = dm.get("status") or "running"
        m["slots_submitted"] = prev_submitted + list(
            dm.get("slots_submitted") or [])
        submitted = set(m["slots_submitted"])
        m["slots_unsubmitted"] = [
            s["slot_id"] for s in registry["slots"]
            if s["slot_id"] not in submitted]
        m["unsubmitted_count"] = len(m["slots_unsubmitted"])
        m["stops"] = prev_stops + list(dm.get("stops") or [])
        m["waits"] = prev_waits + list(dm.get("waits") or [])
        cur_wait = dm.get("total_wait_sec")
        if not cur_wait and driver is not None:
            cur_wait = getattr(driver, "_cum_wait", 0.0)
        m["total_wait_sec"] = prev_wait + float(cur_wait or 0.0)
        m["events"] = prev_events + (
            [resume_event] if resume_event else []) + list(
                dm.get("events") or [])
        ext["snapshot_final"] = final
        ext["snapshot_at"] = time.time()
        ext["snapshot_at_jst"] = mrd.iso_jst(time.time())
        m["sensitivity_run"] = ext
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

    try:
        if backend is not None and getattr(backend, "env", None) \
                is not None:
            try:
                appserver_pid = backend.env.appserver_pid()
            except Exception:
                appserver_pid = None
            seg_info["daemon"] = {
                "run_dir": backend.env.dir,
                "pid": backend.env.proc.pid,
                "appserver_pid": appserver_pid,
                "db": backend.env.db,
                "control_sock": backend.env.csock,
            }
        if run_slot is None:
            sink = ch.RecordSink(records_path)

            def poll_sink(entry):
                with open(poll_path, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(entry, ensure_ascii=False)
                             + "\n")

            run_slot = make_sensitivity_run_slot(
                backend, tasks_by_id, repo, sink=sink,
                poll_log_sink=poll_sink)
        if run_probe is None:
            run_probe = qd.make_acl_probe(backend)
        if quota_driver is None:
            quota_driver = qd.QuotaDriver(
                event_sink=qd.jsonl_event_sink(events_path))
        driver = quota_driver
        snap_thread = threading.Thread(target=snapshot_loop,
                                       daemon=True,
                                       name="manifest-snapshot")
        snap_thread.start()
        write_status(state="running")
        driver.run(remaining, run_slot, run_probe)
        snapshot_stop.set()
        final = merged_manifest(final=True)
        write_snapshot(final=True)
        write_status(state=final["status"],
                     submitted=len(final["slots_submitted"]),
                     unsubmitted=final["unsubmitted_count"])
        return final
    except Exception:
        seg_info["driver_error"] = traceback.format_exc()
        ext["daemon_left_running"] = True
        snapshot_stop.set()
        try:
            write_snapshot(final=True)
        except Exception:
            pass
        write_status(state="driver_error",
                     error="see run-manifest.json sensitivity_run."
                           "segments driver_error and driver.log; "
                           "daemon left running for diagnosis")
        raise
    finally:
        try:
            os.remove(lock_path)
        except OSError:
            pass


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=os.path.expanduser(
        "[MASKED]"))
    ap.add_argument("--registry", default=None)
    ap.add_argument("--run-name", default=RUN_NAME_DEFAULT)
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--check-only", action="store_true",
                    help="完了／残スロットを表示するだけ（起動しない）")
    args = ap.parse_args(argv)
    repo = os.path.abspath(args.repo)
    registry_path = args.registry or os.path.join(
        repo, "hidden",
        "experiment-b-sensitivity-registry-20261212.json")
    out_dir = args.out_dir or os.path.join(
        repo, "hidden", "experiment-b-sensitivity-run-20261212")
    with open(registry_path, encoding="utf-8") as fh:
        registry = json.load(fh)
    info = next_segment_info(out_dir, registry)
    first_remaining = (info["remaining"][0]["slot_id"]
                       if info["remaining"] else None)
    print(f"segment={info['segment']} "
          f"completed={len(info['completed'])} "
          f"remaining={len(info['remaining'])} "
          f"first_remaining={first_remaining}")
    if args.check_only:
        return 0
    if not info["remaining"]:
        print("nothing to run")
        return 0
    segment = info["segment"]
    backend_name = (args.run_name if segment == 1
                    else f"{args.run_name}-r{segment - 1}")
    backend = ch.AclBackend(backend_name)
    backend.start()
    try:
        manifest = drive(backend, registry_path, repo, out_dir,
                         args.run_name,
                         segment_backend_name=backend_name)
    except Exception:
        traceback.print_exc()
        return 1  # デーモンは診断のため残す（drive が記録済み）
    if manifest["status"] in ("completed", "aborted"):
        backend.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""実験B 本計測ドライバの §5.9 実行制御（クォータ対策の事前登録の実装）.

プロトコル v3 §5.9（R6 新設・R7 確定版）の停止・プローブ・再開・打ち切り
手続きを, レジストリの execution_index 順にスロットを駆動する制御層
として実装する. 本モジュールは実行制御のみを担い, スロットの実投入は
呼び出し側が与える run_slot  callable, プローブの実投入は run_probe
callable に委ねる（ACL 実経路の factory を本モジュール末尾に置く）.

実装する規則（§5.9 の逐条対応）:
  - クォータ信号は終端状態 usage_limited. 検出した時点で即時停止し,
    後続スロットを投入しない（休止の開始点 (i)）.
  - wave 境界（第1 wave の開始前を含む）では事前プローブを行い,
    クォータ不足が判明した場合に限り当該 wave は未投入の待機から
    始める（休止の開始点 (ii)）. それ以外の裁量休止は構造的に存在
    しない（待機に入る経路はこの2通りと投入レベル拒否のみ）.
  - turn 生成前の投入レベル拒否（HTTP 429 等）は「未投入の待機」と
    して分類・記録し, §3.5 の無効ラン再試行の対象にしない. 回復後は
    同一スロットを割付順のまま初めて投入する（再試行ではなく待機の
    解消）.
  - プローブは固定プロンプト PROBE_PROMPT（実施計画 §4.7 に逐語固定）
    を, 実験スロットと同一の実行モデル／CLI・同一の ACL 投入経路で
    投入する最小ジョブ. タイムアウト60秒. 合格条件は肯定的定義のみ:
    turn_status == completed かつ空でない有効な出力. usage_limited は
    未回復（待機継続）, 非クォータのエラー・タイムアウト・基盤障害は
    回復とみなさず停止を継続し, 事象を台帳に記録する.
  - プローブ確認は30分間隔. 1回の停止あたり最大24時間, 実行全体の
    累積待機は最大48時間で打ち切る.
  - フラッピング対策: 再開直後の最初の実験スロットが状態3-Q
    （usage_limited）で終端した場合, その停止のプローブ間隔を2時間へ
    エスカレーションする. フラッピングが2回連続した場合は残りの
    待機上限にかかわらずその時点で打ち切る.
  - 打ち切り時点で未投入のスロットは未投入として確定し, 後から
    埋めない. 未投入スロット数と slot_id 一覧を run manifest に明記
    する.
  - 停止・再開の各時点で, 取得可能な範囲で残クォータを記録する
    （取得できない場合はその旨を記録する）.
  - 停止・再開・打ち切りを通じて execution_index の順序は変更しない.

本モジュール自体は本計測を実行しない. 動作確認は FakeBackend +
FakeClock の隔離検証（test_quota_driver.py と検証シナリオ）で行う.
"""
import json, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common_harness as ch  # noqa: E402

# --- §5.9 の固定値（実施計画 §4.7 と対で固定. 本計測中に変更しない） ---
PROBE_PROMPT = "Reply with exactly: PROBE-OK-EXP-B"
PROBE_TASK_ID = "PROBE"          # 実験スロットではない（分母に入れない）
PROBE_TIMEOUT_SEC = 60.0
PROBE_INTERVAL_SEC = 30.0 * 60.0            # 30分
PROBE_INTERVAL_ESCALATED_SEC = 2.0 * 3600.0  # フラッピング時 2時間
MAX_WAIT_PER_STOP_SEC = 24.0 * 3600.0       # 1回の停止あたり 24時間
MAX_CUMULATIVE_WAIT_SEC = 48.0 * 3600.0     # 実行全体の累積 48時間
FLAPPING_ABORT_COUNT = 2                    # 連続2回で打ち切り

DRIVER_VERSION = "quota_driver-20261212-1"


class SubmissionRejected(Exception):
    """投入レベル拒否: turn が生成される前に投入行為そのものが拒否
    された（HTTP 429 等）. 当該スロットは投入されていないものとして
    「未投入の待機」に入る（§5.9. §3.5 の無効ラン再試行の対象外）."""

    def __init__(self, message="", status_code=None, quota_related=True):
        super().__init__(message)
        self.status_code = status_code
        self.quota_related = quota_related


_QUOTA_HINTS = ("429", "rate limit", "rate_limit", "quota",
                "usage_limited", "too many requests")


def is_quota_rejection(exc):
    """例外がクォータ／レート制限による投入レベル拒否かどうか.
    SubmissionRejected（quota_related）か, HTTP 429 を含む例外を
    クォータ拒否とみなす."""
    if isinstance(exc, SubmissionRejected):
        return bool(exc.quota_related)
    code = getattr(exc, "status_code", None) or getattr(exc, "status", None)
    if code == 429:
        return True
    msg = str(exc).lower()
    return any(h in msg for h in _QUOTA_HINTS)


def classify_probe(outcome):
    """プローブ結果の分類. 戻り値は (分類, 詳細):
      "recovered"      : 合格条件（肯定的定義）を満たした
      "quota_exhausted": usage_limited. 未回復として待機を継続する
      "probe_failure"  : 非クォータのエラー・タイムアウト・基盤障害・
                         空の出力. 回復とはみなさず停止を継続する
    outcome は dict: turn_status / terminal_state / output_nonempty /
    timed_out / error（任意）."""
    if outcome.get("terminal_state") == "usage_limited":
        return "quota_exhausted", "terminal_state=usage_limited"
    if outcome.get("turn_status") == "completed" and \
            outcome.get("output_nonempty"):
        return "recovered", "turn_status=completed, output non-empty"
    if outcome.get("timed_out") or outcome.get("terminal_state") is None:
        return "probe_failure", "timeout (no terminal state within 60s)"
    if outcome.get("error"):
        return "probe_failure", "non-quota error"
    if outcome.get("turn_status") == "completed":
        return "probe_failure", "empty output"
    return "probe_failure", \
        f"terminal_state={outcome.get('terminal_state')}"


class _AbortRun(Exception):
    def __init__(self, reason):
        super().__init__(reason["kind"])
        self.reason = reason


class QuotaDriver:
    """§5.9 の実行制御. clock は now()/sleep(sec) を持つ時刻源
    （common_harness の RealClock / FakeClock と互換）.
    remaining_quota_fn: 残クォータを取得する任意の callable.
    戻り値をそのまま記録し, 例外・未設定の場合は「取得できない旨」を
    記録する（§5.9 の記録項）.
    event_sink: イベント dict を受ける任意の callable（台帳 JSONL 等）.
    イベントは manifest の events にも全て残る."""

    def __init__(self, clock=None,
                 probe_interval_sec=PROBE_INTERVAL_SEC,
                 escalated_interval_sec=PROBE_INTERVAL_ESCALATED_SEC,
                 max_wait_per_stop_sec=MAX_WAIT_PER_STOP_SEC,
                 max_cumulative_wait_sec=MAX_CUMULATIVE_WAIT_SEC,
                 remaining_quota_fn=None, event_sink=None):
        self.clock = clock or ch.RealClock()
        self.probe_interval_sec = float(probe_interval_sec)
        self.escalated_interval_sec = float(escalated_interval_sec)
        self.max_wait_per_stop_sec = float(max_wait_per_stop_sec)
        self.max_cumulative_wait_sec = float(max_cumulative_wait_sec)
        self.remaining_quota_fn = remaining_quota_fn
        self.event_sink = event_sink
        self._reset_state()

    def _reset_state(self):
        self.manifest = None
        self._cum_wait = 0.0          # 確定した累積待機（停止終了時に加算）
        self._flap_streak = 0         # 連続フラッピング回数
        self._first_slot_pending = False  # 再開直後の最初のスロット待ち

    # ------------------------------------------------------------ 記録
    def _event(self, kind, **fields):
        ev = {"kind": kind, "at": self.clock.now()}
        ev.update(fields)
        self.manifest["events"].append(ev)
        if self.event_sink is not None:
            self.event_sink(ev)
        return ev

    def _remaining_quota(self):
        """残クォータの記録値. 取得できない場合はその旨を返す."""
        if self.remaining_quota_fn is None:
            return {"available": False,
                    "reason": "no quota source configured"}
        try:
            value = self.remaining_quota_fn()
        except Exception as e:  # 取得失敗はその旨を記録して続行する
            return {"available": False, "reason": f"error: {e}"}
        if value is None:
            return {"available": False, "reason": "source returned None"}
        return {"available": True, "value": value}

    # ------------------------------------------------------------ 待機
    def _enter_stop(self, trigger, pending_slot_id, detail=""):
        """停止手続き. プローブで回復が確認できれば再開して戻る.
        上限到達時は _AbortRun を送出する.
        trigger: "usage_limited" | "flapping" | "submission_rejected" |
                 "wave_boundary_preprobe"
        戻り値: 停止の記録 dict（manifest の stops に追加済み）."""
        now = self.clock.now()
        interval = (self.escalated_interval_sec if trigger == "flapping"
                    else self.probe_interval_sec)
        stop = {"trigger": trigger, "detail": detail,
                "pending_slot_id": pending_slot_id,
                "started_at": now, "ended_at": None,
                "probe_interval_sec": interval, "probes": [],
                "remaining_quota_at_stop": self._remaining_quota(),
                "remaining_quota_at_resume": None, "outcome": None}
        self.manifest["stops"].append(stop)
        wait = {"slot_id": pending_slot_id, "started_at": now,
                "ended_at": None, "reason": trigger, "outcome": None}
        self.manifest["waits"].append(wait)
        self._event("quota_stop_started", trigger=trigger,
                    pending_slot_id=pending_slot_id,
                    probe_interval_sec=interval,
                    remaining_quota=stop["remaining_quota_at_stop"])
        try:
            self._probe_loop(stop)
        except _AbortRun:
            stop["ended_at"] = self.clock.now()
            stop["outcome"] = "aborted"
            wait["ended_at"] = stop["ended_at"]
            wait["outcome"] = "unsubmitted_aborted"
            self._cum_wait += stop["ended_at"] - stop["started_at"]
            raise
        stop["ended_at"] = self.clock.now()
        stop["outcome"] = "resumed"
        stop["remaining_quota_at_resume"] = self._remaining_quota()
        wait["ended_at"] = stop["ended_at"]
        wait["outcome"] = "submitted_after_wait"
        self._cum_wait += stop["ended_at"] - stop["started_at"]
        self._first_slot_pending = True
        self._event("quota_resumed", trigger=trigger,
                    pending_slot_id=pending_slot_id,
                    wait_sec=stop["ended_at"] - stop["started_at"],
                    remaining_quota=stop["remaining_quota_at_resume"])
        return stop

    def _probe_loop(self, stop):
        """上限の範囲でプローブを繰り返す. 回復したら戻る.
        上限到達時は _AbortRun."""
        interval = stop["probe_interval_sec"]
        while True:
            now = self.clock.now()
            elapsed_stop = now - stop["started_at"]
            elapsed_cum = self._cum_wait + elapsed_stop
            if elapsed_stop >= self.max_wait_per_stop_sec:
                raise _AbortRun({
                    "kind": "max_wait_per_stop",
                    "detail": f"per-stop wait {elapsed_stop:.0f}s >= "
                              f"{self.max_wait_per_stop_sec:.0f}s",
                    "at": now})
            if elapsed_cum >= self.max_cumulative_wait_sec:
                raise _AbortRun({
                    "kind": "max_cumulative_wait",
                    "detail": f"cumulative wait {elapsed_cum:.0f}s >= "
                              f"{self.max_cumulative_wait_sec:.0f}s",
                    "at": now})
            step = min(interval,
                       self.max_wait_per_stop_sec - elapsed_stop,
                       self.max_cumulative_wait_sec - elapsed_cum)
            self.clock.sleep(step)
            if step < interval:
                continue  # 上限に到達したのでループ先頭で打ち切る
            outcome = self._run_probe()
            cls, detail = classify_probe(outcome)
            rec = {"at": self.clock.now(), "classification": cls,
                   "detail": detail,
                   "turn_status": outcome.get("turn_status"),
                   "terminal_state": outcome.get("terminal_state")}
            stop["probes"].append(rec)
            self._event("probe", classification=cls, detail=detail,
                        turn_status=rec["turn_status"],
                        terminal_state=rec["terminal_state"])
            if cls == "recovered":
                return
            # quota_exhausted / probe_failure は回復とみなさず継続する

    # ------------------------------------------------------------ 本体
    def run(self, slots, run_slot, run_probe):
        """slots を execution_index 順に駆動する.
        run_slot(slot) -> レコード dict（terminal_state を含む）.
          SubmissionRejected を送出したら未投入の待機として扱う.
        run_probe() -> プローブ結果 dict（classify_probe の入力形式）.
        戻り値: run manifest dict."""
        self._reset_state()
        self._run_probe = run_probe
        ordered = sorted(slots, key=lambda s: s["execution_index"])
        self.manifest = {
            "driver": DRIVER_VERSION,
            "probe_prompt": PROBE_PROMPT,
            "probe_timeout_sec": PROBE_TIMEOUT_SEC,
            "limits": {
                "probe_interval_sec": self.probe_interval_sec,
                "probe_interval_escalated_sec":
                    self.escalated_interval_sec,
                "max_wait_per_stop_sec": self.max_wait_per_stop_sec,
                "max_cumulative_wait_sec":
                    self.max_cumulative_wait_sec},
            "started_at": self.clock.now(), "finished_at": None,
            "status": None, "abort_reason": None,
            "slots_submitted": [], "slots_unsubmitted": [],
            "unsubmitted_count": 0,
            "total_wait_sec": 0.0,
            "stops": [], "waits": [], "events": []}
        self._event("run_started", n_slots=len(ordered))
        idx = 0
        prev_wave = None
        try:
            while idx < len(ordered):
                slot = ordered[idx]
                # ---- wave 境界の事前プローブ（休止の開始点 (ii)）
                if slot.get("wave") is not None and \
                        slot["wave"] != prev_wave:
                    self._wave_boundary_probe(slot)
                    prev_wave = slot["wave"]
                # ---- スロット投入（投入レベル拒否は未投入の待機）
                try:
                    rec = run_slot(slot)
                except SubmissionRejected as e:
                    self._event(
                        "submission_rejected_wait",
                        slot_id=slot["slot_id"],
                        detail=str(e), status_code=e.status_code)
                    self._enter_stop("submission_rejected",
                                     slot["slot_id"], detail=str(e))
                    continue  # 回復後に同一スロットを初めて投入する
                except Exception as e:
                    if is_quota_rejection(e):
                        self._event(
                            "submission_rejected_wait",
                            slot_id=slot["slot_id"], detail=str(e))
                        self._enter_stop("submission_rejected",
                                         slot["slot_id"], detail=str(e))
                        continue
                    self._event("slot_error", slot_id=slot["slot_id"],
                                detail=f"{type(e).__name__}: {e}")
                    raise
                self.manifest["slots_submitted"].append(slot["slot_id"])
                terminal_state = rec.get("terminal_state")
                self._event("slot_terminal", slot_id=slot["slot_id"],
                            terminal_state=terminal_state,
                            turn_status=rec.get("turn_status"))
                idx += 1
                if terminal_state == "usage_limited":
                    # 状態3-Q. 後続が無ければ停止手続きは不要.
                    if idx >= len(ordered):
                        self._note_first_slot_outcome(flapping=False)
                        break
                    if self._first_slot_pending:
                        # 再開直後の最初のスロットが 3-Q = フラッピング
                        self._flap_streak += 1
                        self._first_slot_pending = False
                        self._event(
                            "flapping_detected",
                            slot_id=slot["slot_id"],
                            streak=self._flap_streak)
                        if self._flap_streak >= FLAPPING_ABORT_COUNT:
                            raise _AbortRun({
                                "kind": "flapping_circuit_breaker",
                                "detail": "flapping twice in a row",
                                "at": self.clock.now()})
                        self._enter_stop(
                            "flapping", ordered[idx]["slot_id"],
                            detail=f"first slot after resume "
                                   f"{slot['slot_id']} ended usage_limited")
                    else:
                        self._enter_stop(
                            "usage_limited", ordered[idx]["slot_id"],
                            detail=f"slot {slot['slot_id']} ended "
                                   f"usage_limited")
                else:
                    self._note_first_slot_outcome(flapping=False)
        except _AbortRun as ab:
            self.manifest["status"] = "aborted"
            self.manifest["abort_reason"] = ab.reason
            self._event("run_aborted", reason=ab.reason)
        else:
            self.manifest["status"] = "completed"
            self._event("run_completed")
        # 打ち切り時は未投入スロットを確定し, manifest に明記する
        submitted = set(self.manifest["slots_submitted"])
        self.manifest["slots_unsubmitted"] = [
            s["slot_id"] for s in ordered if s["slot_id"] not in submitted]
        self.manifest["unsubmitted_count"] = \
            len(self.manifest["slots_unsubmitted"])
        self.manifest["total_wait_sec"] = self._cum_wait
        self.manifest["finished_at"] = self.clock.now()
        return self.manifest

    def _note_first_slot_outcome(self, flapping):
        """再開直後の最初のスロットが 3-Q でなく終端したら, フラッ
        ピングの連続をリセットする."""
        if self._first_slot_pending:
            self._first_slot_pending = False
            self._flap_streak = 0

    def _wave_boundary_probe(self, slot):
        """wave 境界の事前プローブ. クォータ不足が判明した場合に限り
        未投入の待機（停止手続き）に入る. 合格なら何もしない.
        非クォータの失敗は不足の判明ではないため, 事象を記録して
        投入を続行する（休止の開始点は §5.9 の2通りに限る）."""
        outcome = self._run_probe()
        cls, detail = classify_probe(outcome)
        self._event("wave_preprobe", slot_id=slot["slot_id"],
                    wave=slot.get("wave"), classification=cls,
                    detail=detail)
        if cls == "quota_exhausted":
            self._enter_stop("wave_boundary_preprobe", slot["slot_id"],
                             detail="pre-probe at wave boundary found "
                                    "quota exhausted")
        elif cls == "probe_failure":
            self._event("wave_preprobe_inconclusive",
                        slot_id=slot["slot_id"], detail=detail)


# ------------------------------------------------------ ACL 実経路 factory
def probe_outcome_from_record(rec):
    """ランナーのレコードからプローブ結果 dict を作る.
    空の出力の判定: 終端 completed で exec_failed が立つ場合は
    エラーまたは結果が空であり, いずれも「空でない有効な出力」は
    得られていない（§3.5 の機械判定と同一の基礎）."""
    ts = rec.get("terminal_state")
    nonempty = ts == "completed" and not rec.get("exec_failed")
    return {"turn_status": rec.get("turn_status"),
            "terminal_state": ts,
            "output_nonempty": bool(nonempty),
            "timed_out": ts is None,
            "error": bool(rec.get("exec_failed")) and ts == "failed"}


def make_acl_probe(backend, clock=None):
    """ACL 投入経路のプローブ. 実験スロットと同一のバックエンド
    （同一の実行モデル／CLI）へ, 固定プロンプトの最小ジョブを
    タイムアウト60秒で投入する. プローブは実験スロットではなく,
    レコードは集計の分母に入れない（sink へは書かない）."""
    def run_probe():
        runner = ch.B3Runner(backend, clock=clock,
                             t3_source="collation",
                             timeout_sec=PROBE_TIMEOUT_SEC,
                             obs_limit_sec=PROBE_TIMEOUT_SEC)
        rec = runner.run({"task_id": PROBE_TASK_ID,
                          "prompt": PROBE_PROMPT}, trial=1)
        return probe_outcome_from_record(rec)
    return run_probe


def make_acl_run_slot(backend, tasks_by_id, repo_root, sink=None,
                      poll_log_sink=None):
    """レジストリのスロットを ACL 隔離デーモンへ投入する run_slot.
    A6／A7 の受け入れ確認ドライバと同一の構成（prepare_slot_workdir
    で初期コピーを生成し, 条件ごとにランナーを組む）.
    投入レベル拒否は SubmissionRejected に正規化して送出する."""
    def run_slot(slot):
        task = tasks_by_id[slot["task_id"]]
        prep = ch.prepare_slot_workdir(slot, task, repo_root)
        timeout = slot["timeout_min"] * 60.0
        obs = slot["observation_limit_min"] * 60.0
        cond = slot["condition"]
        if cond == "B3":
            runner = ch.B3Runner(backend, t3_source="collation",
                                 timeout_sec=timeout, obs_limit_sec=obs)
        elif cond in ("B2B", "B2R"):
            runner = ch.B2Runner(
                backend, poll_interval_sec=slot["delta_sec"],
                arm_label=cond,
                phase_offset_sec=slot["phase_offset_min"] * 60.0,
                timeout_sec=timeout, obs_limit_sec=obs)
        else:
            raise ValueError(f"unknown condition: {cond}")
        try:
            rec = runner.run(
                {"task_id": slot["task_id"], "prompt": prep["instruction"],
                 "cwd": prep["workdir"]}, trial=slot["rep"])
        except SubmissionRejected:
            raise
        except Exception as e:
            if is_quota_rejection(e):
                raise SubmissionRejected(str(e)) from e
            raise
        if sink is not None:
            sink.write(rec)
        if poll_log_sink is not None and hasattr(runner, "poll_log"):
            for e in runner.poll_log:
                poll_log_sink(e)
        return rec
    return run_slot


def write_manifest(manifest, path):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=1, default=str)


def jsonl_event_sink(path):
    """台帳用の JSONL イベント sink を返す."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    def sink(ev):
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(ev, ensure_ascii=False) + "\n")
    return sink

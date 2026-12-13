#!/usr/bin/env python3
"""実験B 共通ハーネス（準備作業 P2）.

B1／B2／B3 の各腕を, 同一のタスク投入・記録形式で回すための土台.
記録形式は集計プログラム aggregate.py の入力スキーマと同一であり,
各ランナーの出力レコードはそのまま集計へ渡せる.

隔離前提: 実バックエンド (AclBackend) は agent-control の drills/harness.py
の Env を使い, ランごとに専用 DB・ソケットを持つ隔離デーモンだけを相手に
する. 本番デーモン (~/.local/state/agent-control/) には接続しない.
本モジュールは実験の実行（本計測）を行わない. 投入・検知の機構と
記録形式の整備が目的であり, 動作確認は FakeBackend（決定的な疑似
バックエンド）で行う.

腕ごとの検知方式:
  B3: イベント駆動. デーモンの終端イベント到達を待ち, T3 は制御側の
      完了記録時刻 (jobs.completed_at) とする.
  B2: 純プログラムのポーリング. スロットの投入時刻 T1 を原点とする
      グリッド (t0 + 位相オフセット + kΔ. v3 §5.5 の統一) で状態照会し,
      終端状態の照合が初めて成功した照会時刻を T3 とする. 全照会
      （検知しなかった照会を含む）を poll_log に記録する（照会ごとの
      CPU 時間 cpu_sec を含む. §2.5 の CPU・IPC 負荷の基礎データ）.
      基礎間隔で取得した poll_log から粗い間隔 Δ' の検知時刻を間引きで
      導出する関数 derive_t3_from_poll_log を備える (§5.2 の感度導出).
      v3 では B2Runner に arm_label="B2B" (Δ=Δ_main) または "B2R"
      (Δ=900秒, 参照条件) を与えて使う.
  B1: 起床ベース. 起床時刻列（間隔または明示オフセット列）と任意の
      安全網間隔で照合を行い, 初めて照合が成功した時刻を T3 とする.
      起床仕様の具体値は未固定 (G3) のためパラメータとして受ける.
      checker は照合行為の差し替え点（既定は状態照会そのもの）.
T2 は全腕共通で, 検知方式に依らない実行主体側の記録
（rollout の task_complete）から独立に取得する.
実行失敗の判定 (§3.5) はランナーが機械的に行う: 実行主体のエラー /
タスク別タイムアウト到達 / 結果が空, のいずれかで exec_failed=True.
レコードには終端状態そのものを運ぶ任意フィールド terminal_state を
含める（2026-12-12, A9 残件対応）: バックエンドが返した終端状態
（TERMINAL_STATES のいずれか. 終端に到達しなかった場合は None）.
集計側はこのフィールドで状態3-Q（usage_limited の独立サブ分類,
§3.1・§5.9）を算出する. 後方互換: 本フィールドを持たない既存
レコードは「終端状態不明」として扱い, 集計側は欠落を None と同じに
読む（状態3-Q には分類しない. 区別不能なものとして通常の状態3に
落ちる）. validate_record は欠落を許容し, 存在する場合は型と値域
（TERMINAL_STATES または None）を検証する.
"""
import hashlib, json, os, shutil, sys, time

# B1／B2 は v2 時代の条件コード（歴史的レコード・aggregate.py 用）.
# B2B／B2R／B3 が v3 の条件コード（B2B=主比較 Δ_main, B2R=参照 Δ=15分）.
ARMS = ("B1", "B2", "B2B", "B2R", "B3")
TERMINAL_STATES = ("completed", "failed", "interrupted", "usage_limited",
                   "cancelled")

RECORD_FIELDS = {
    "job_id": str, "task_id": str, "arm": str, "trial": int,
    "t1": (int, float), "t2": (int, float, type(None)),
    "t3": (int, float, type(None)), "turn_status": (str, type(None)),
    "interrupted": bool, "cancelled": bool, "exec_failed": bool,
    "exec_count": int, "obs_end": (int, float, type(None)),
    "observed_until": (int, float, type(None)),
}

# 任意フィールド（欠落を許容する後方互換フィールド）.
# terminal_state: 終端状態そのもの（TERMINAL_STATES のいずれか, または
# None）. 欠落した既存レコードは「終端状態不明」として扱う（モジュール
# docstring の後方互換の項を参照）.
OPTIONAL_RECORD_FIELDS = {
    "terminal_state": (str, type(None)),
}


def validate_record(rec):
    """共通記録形式の検証. 問題があれば ValueError."""
    for name, types in RECORD_FIELDS.items():
        if name not in rec:
            raise ValueError(f"record missing field: {name}")
        if not isinstance(rec[name], types):
            raise ValueError(f"record field {name} has wrong type: "
                             f"{type(rec[name])}")
    for name, types in OPTIONAL_RECORD_FIELDS.items():
        if name not in rec:
            continue  # 欠落は「不明」として許容する（後方互換）
        if not isinstance(rec[name], types):
            raise ValueError(f"record field {name} has wrong type: "
                             f"{type(rec[name])}")
        if rec[name] is not None and rec[name] not in TERMINAL_STATES:
            raise ValueError(f"unknown terminal_state: {rec[name]}")
    if rec["arm"] not in ARMS:
        raise ValueError(f"unknown arm: {rec['arm']}")
    return True


class RecordSink:
    """レコードを JSONL で追記保存する（集計への受け渡し形式）."""
    def __init__(self, path):
        self.path = path
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    def write(self, rec):
        validate_record(rec)
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


class RealClock:
    def now(self):
        return time.time()

    def sleep(self, sec):
        if sec > 0:
            time.sleep(sec)


class FakeClock:
    """決定的な時刻源（テスト用）. sleep で時刻だけが進む."""
    def __init__(self, start=1_800_000_000.0):
        self.t = float(start)

    def now(self):
        return self.t

    def sleep(self, sec):
        if sec > 0:
            self.t += sec


# ---------------------------------------------------------------- バックエンド
class FakeBackend:
    """脚本化された疑似バックエンド（動作確認用）. 本番・隔離デーモンには
    接続しない. plan は投入順に消費される dict のリスト:
      {"delay_sec": 完了までの秒数, "outcome": "completed"|"failed"|
       "interrupted"|"usage_limited"|"empty"|"never",
       "exec_count": 任意}
    outcome の意味: failed=ターン失敗, empty=完了したが結果が空,
    never=終端に到達しない（タイムアウト判定の確認用）."""

    def __init__(self, clock, plans):
        self.clock = clock
        self.plans = list(plans)
        self.jobs = {}
        self._seq = 0

    def submit(self, task):
        plan = self.plans.pop(0) if self.plans else {"delay_sec": 0,
                                                     "outcome": "completed"}
        self._seq += 1
        job_id = f"fake-{self._seq:04d}"
        self.jobs[job_id] = {"plan": plan, "submitted_at": self.clock.now(),
                             "task": task}
        return {"job_id": job_id}

    def _state_of(self, job_id):
        j = self.jobs[job_id]
        plan = j["plan"]
        done_at = j["submitted_at"] + plan.get("delay_sec", 0)
        if plan["outcome"] == "never" or self.clock.now() < done_at:
            return {"state": "running", "turn_status": None,
                    "t2": None, "t3_event": None,
                    "result_empty": False, "error": False}
        oc = plan["outcome"]
        turn = {"completed": "completed", "empty": "completed",
                "failed": "failed", "interrupted": "interrupted",
                "usage_limited": "completed"}[oc]
        state = {"completed": "completed", "empty": "completed",
                 "failed": "failed", "interrupted": "interrupted",
                 "usage_limited": "usage_limited"}[oc]
        return {"state": state, "turn_status": turn,
                "t2": None if oc == "interrupted" else done_at,
                "t3_event": done_at + plan.get("detect_lag_sec", 0.05),
                "result_empty": oc == "empty",
                "error": oc == "failed"}

    def status(self, handle):
        return self._state_of(handle["job_id"])

    def wait_terminal(self, handle, timeout_sec):
        """イベント駆動側の待ち: 終端まで時計を進めて状態を返す."""
        j = self.jobs[handle["job_id"]]
        done_at = j["submitted_at"] + j["plan"].get("delay_sec", 0)
        if j["plan"]["outcome"] != "never" and \
                done_at <= self.clock.now() + timeout_sec:
            self.clock.sleep(max(0.0, done_at - self.clock.now()))
        else:
            self.clock.sleep(timeout_sec)
        return self.status(handle)

    def interrupt(self, handle):
        j = self.jobs[handle["job_id"]]
        j["plan"] = {"delay_sec": 0, "outcome": "interrupted"}
        j["submitted_at"] = self.clock.now()
        return {"ok": True}


class AclBackend:
    """隔離 ACL デーモンへの実バックエンド. agent-control の drills Env を
    ラン専用ディレクトリで使う（本番未接続）. T2 は rollout の
    task_complete を thread_id/turn_id で照合して独立取得する."""

    def __init__(self, run_name, config=None):
        base = os.path.expanduser("[MASKED]")
        sys.path.insert(0, base)
        sys.path.insert(0, os.path.join(base, "drills"))
        from harness import Env  # agent-control/drills/harness.py
        self.env = Env(run_name, config=config)
        self.base = base

    def start(self):
        self.env.start()

    def stop(self):
        self.env.stop()

    def submit(self, task):
        kw = {}
        if task.get("verify_spec") is not None:
            kw["verify_spec"] = task["verify_spec"]
        if task.get("cwd") is not None:
            # 作業ディレクトリをジョブの cwd にする. サンドボックス
            # (workspace-write) の書き込み範囲は cwd 配下のため,
            # fixture の作業ディレクトリで作業するタスクでは必須.
            # (2026-12-11 fixture 受け入れ確認ランで判明し追加)
            kw["cwd"] = task["cwd"]
        resp = self.env.submit(task["prompt"], **kw)
        return {"job_id": resp["job_id"]}

    def status(self, handle):
        row = self.env.status_of(handle["job_id"])
        return {"state": row.get("state"),
                "turn_status": row.get("turn_status"),
                "t2": None,  # T2 は rollout から独立取得する (extract_t2)
                "t3_event": row.get("completed_at"),
                "result_empty": not (row.get("result_text") or ""),
                "error": bool(row.get("error_info")),
                "_row": row}

    def extract_t2(self, handle):
        """status 行の thread_id/turn_id から rollout を照合し task_complete
        の時刻 (epoch 秒) を返す. 予備検証 第2弾の抽出規則 E2 と同一方式."""
        import re
        from datetime import datetime
        row = self.env.status_of(handle["job_id"])
        thread_id, turn_id = row.get("thread_id"), row.get("turn_id")
        if not thread_id or not turn_id:
            return None
        sessions = os.path.expanduser("~/.codex/sessions")
        for root, _dirs, files in os.walk(sessions):
            for f in files:
                if not (f.startswith("rollout-") and f.endswith(".jsonl")):
                    continue
                if thread_id not in f:
                    continue
                with open(os.path.join(root, f), encoding="utf-8") as fh:
                    for line in fh:
                        try:
                            obj = json.loads(line)
                        except Exception:
                            continue
                        pl = obj.get("payload") or {}
                        if obj.get("type") == "event_msg" and \
                                pl.get("type") == "task_complete" and \
                                pl.get("turn_id") == turn_id:
                            dt = datetime.fromisoformat(
                                obj["timestamp"].replace("Z", "+00:00"))
                            return dt.timestamp()
        return None

    def wait_terminal(self, handle, timeout_sec):
        end = time.time() + timeout_sec
        while time.time() < end:
            st = self.status(handle)
            if st["state"] in TERMINAL_STATES:
                return st
            time.sleep(0.5)
        return self.status(handle)

    def interrupt(self, handle):
        return self.env.ctl({"cmd": "interrupt", "job_id": handle["job_id"]})


# ---------------------------------------------------------------- ランナー
class BaseRunner:
    arm = None

    def __init__(self, backend, clock=None, timeout_sec=3600.0,
                 obs_limit_sec=None):
        self.backend = backend
        self.clock = clock or RealClock()
        self.timeout_sec = timeout_sec      # タスク別タイムアウト (§3.5)
        self.obs_limit_sec = obs_limit_sec  # 観測上限（T1 起点）

    # 腕ごとの検知: 終端状態の照合が初めて成功した時刻 (epoch 秒) を返す.
    # 観測上限までに検知できなければ None.
    def detect(self, handle, t1):
        raise NotImplementedError

    def run(self, task, trial=1):
        t1 = self.clock.now()
        handle = self.backend.submit(task)
        deadline = t1 + (self.obs_limit_sec
                         if self.obs_limit_sec is not None
                         else self.timeout_sec)
        t3 = self.detect(handle, t1)
        st = self.backend.status(handle)
        # T2 は検知方式に依らない独立取得を優先する
        t2 = None
        extract = getattr(self.backend, "extract_t2", None)
        if extract is not None:
            t2 = extract(handle)
        if t2 is None:
            t2 = st.get("t2")
        # 実行失敗の機械判定 (§3.5): エラー / タイムアウト / 結果が空
        terminal = st["state"] in TERMINAL_STATES
        exec_failed = bool(st.get("error")) or not terminal or \
            (terminal and st["state"] == "completed"
             and st.get("result_empty"))
        # 終端状態そのもの（状態3-Q の算出用. 終端未到達なら None）
        terminal_state = st["state"] if terminal else None
        rec = {"job_id": handle["job_id"], "task_id": task["task_id"],
               "arm": self.arm, "trial": trial, "t1": t1, "t2": t2,
               "t3": t3, "turn_status": st.get("turn_status"),
               "terminal_state": terminal_state,
               "interrupted": st.get("turn_status") == "interrupted"
               or st["state"] == "interrupted",
               "cancelled": st["state"] == "cancelled",
               "exec_failed": exec_failed,
               "exec_count": task.get("exec_count", 1),
               "obs_end": deadline, "observed_until": None}
        validate_record(rec)
        return rec


class B3Runner(BaseRunner):
    """イベント駆動: 終端イベントの到達を待つ.

    T3 の取り方 (t3_source):
      "proxy"    : 制御側の完了記録時刻 (バックエンドの t3_event.
                   ACL では jobs.completed_at) を T3 とする. v2 時代の
                   既定動作であり, 代理値である.
      "collation": ハーネス側で job_id と終端状態の照合が初めて成功した
                   時刻 (wait_terminal が終端を返した時刻) を T3 とする.
                   v3 §2.4 の共通終端の統一はこちらであり, 本計測では
                   こちらを使う. 代理値 (completed_at) との差異は
                   last_t3_proxy / last_t3_collation に残し, A6 で定量化
                   できるようにする.
    """
    arm = "B3"

    def __init__(self, backend, clock=None, t3_source="proxy", **kw):
        super().__init__(backend, clock=clock, **kw)
        if t3_source not in ("proxy", "collation"):
            raise ValueError(f"unknown t3_source: {t3_source}")
        self.t3_source = t3_source
        self.last_t3_proxy = None
        self.last_t3_collation = None

    def detect(self, handle, t1):
        st = self.backend.wait_terminal(handle, self.timeout_sec)
        if st["state"] in TERMINAL_STATES:
            self.last_t3_proxy = st.get("t3_event")
            self.last_t3_collation = self.clock.now()
            if self.t3_source == "collation":
                return self.last_t3_collation
            return self.last_t3_proxy
        return None


class B2Runner(BaseRunner):
    """純プログラムのポーリング. グリッド原点はスロットの投入時刻 T1
    (v3 §5.5. grid_origin を明示した場合はそちら), 照会時刻は
    原点 + 位相オフセット + kΔ (k=0, 1, 2, ...).
    poll_interval_sec: v3 の主比較 (B2B) では Δ_main=30 秒, 参照条件
    (B2R) では 900 秒. 感度ランでは基礎間隔で全照会を記録し, 粗い間隔の
    検知時刻は derive_t3_from_poll_log で導出する.
    arm_label: v3 の条件コード ("B2B" / "B2R"). 省略時は "B2" (v2 互換).
    poll_log の各照会には照会プログラムの CPU 時間 (cpu_sec) を含める
    (§2.5 の CPU・IPC 負荷. プロセス CPU 時間の差分で測る)."""
    arm = "B2"

    def __init__(self, backend, clock=None, poll_interval_sec=900.0,
                 grid_origin=None, record_until_limit=False,
                 arm_label=None, phase_offset_sec=0.0, **kw):
        super().__init__(backend, clock=clock, **kw)
        if arm_label is not None:
            if arm_label not in ARMS:
                raise ValueError(f"unknown arm_label: {arm_label}")
            self.arm = arm_label
        self.poll_interval_sec = poll_interval_sec
        self.grid_origin = grid_origin
        self.phase_offset_sec = phase_offset_sec
        # 感度ラン用: 検知後も観測上限まで照会を続け, 間引き導出に使える
        # 基礎ログを残す (§5.2). 主ランでは False（検知で打ち切る）.
        self.record_until_limit = record_until_limit
        self.poll_log = []  # 全照会の記録（ジョブ横断）

    def detect(self, handle, t1):
        if self.grid_origin is None:
            self.grid_origin = t1
        limit = t1 + (self.obs_limit_sec
                      if self.obs_limit_sec is not None
                      else self.timeout_sec)
        first_detected = None
        k = 0
        while True:
            sched = (self.grid_origin + self.phase_offset_sec
                     + k * self.poll_interval_sec)
            if sched > limit:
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
            observed = bool(st and st["state"] in TERMINAL_STATES)
            self.poll_log.append({
                "job_id": handle["job_id"], "scheduled": sched,
                "started": started, "responded_at": responded,
                "response_ok": ok, "failed": failed,
                "observed_state": st["state"] if st else None,
                "observed_terminal": observed, "cpu_sec": cpu_sec})
            if observed and first_detected is None:
                # T3 は照会応答で終端状態を初めて認識した時刻 (§2.4).
                # FakeClock では started と一致する.
                first_detected = responded
                if not self.record_until_limit:
                    return first_detected
            k += 1


def derive_t3_from_poll_log(poll_log, delta_sec, origin,
                            phase_offset_sec=0.0):
    """基礎間隔の poll_log から, 間隔 delta_sec のグリッドでの検知時刻を
    間引きで導出する (§5.2). グリッドは origin + phase_offset_sec + kΔ.
    グリッド照会に対応する実観測行のうち, 最初に終端を観測した行の
    照会時刻を返す. 無ければ None."""
    best = None
    for e in poll_log:
        offset = e["started"] - origin - phase_offset_sec
        if offset < -1e-9:
            continue
        k = round(offset / delta_sec)
        if abs(offset - k * delta_sec) > 1e-6:
            continue  # グリッドに乗らない基礎照会は使わない
        if e["observed_terminal"]:
            t = origin + phase_offset_sec + k * delta_sec
            if best is None or t < best:
                best = t
    return best


class B1Runner(BaseRunner):
    """起床ベースの能動確認. wake_interval_sec または wake_offsets_sec で
    起床列を決め, safety_net_interval_sec があれば安全網の照会時刻を
    合流させる. 起床仕様の具体値は未固定 (G3) のため必須パラメータ."""
    arm = "B1"

    def __init__(self, backend, clock=None, wake_interval_sec=None,
                 wake_offsets_sec=None, safety_net_interval_sec=None,
                 checker=None, **kw):
        super().__init__(backend, clock=clock, **kw)
        if wake_interval_sec is None and wake_offsets_sec is None:
            raise ValueError("B1 requires a wake schedule "
                             "(wake_interval_sec or wake_offsets_sec)")
        self.wake_interval_sec = wake_interval_sec
        self.wake_offsets_sec = wake_offsets_sec
        self.safety_net_interval_sec = safety_net_interval_sec
        self.checker = checker or (lambda st: st["state"] in TERMINAL_STATES)
        self.check_log = []

    def _wake_times(self, t1, limit):
        times = set()
        if self.wake_offsets_sec is not None:
            times.update(t1 + o for o in self.wake_offsets_sec)
        else:
            t = t1 + self.wake_interval_sec
            while t <= limit:
                times.add(t)
                t += self.wake_interval_sec
        if self.safety_net_interval_sec is not None:
            t = t1 + self.safety_net_interval_sec
            while t <= limit:
                times.add(t)
                t += self.safety_net_interval_sec
        return sorted(t for t in times if t <= limit)

    def detect(self, handle, t1):
        limit = t1 + (self.obs_limit_sec
                      if self.obs_limit_sec is not None
                      else self.timeout_sec)
        for wt in self._wake_times(t1, limit):
            self.clock.sleep(max(0.0, wt - self.clock.now()))
            st = self.backend.status(handle)
            hit = bool(self.checker(st))
            self.check_log.append({"job_id": handle["job_id"],
                                   "wake_at": wt, "collated": hit})
            if hit:
                return wt
        return None


def fixture_manifest_sha256(base_dir):
    """fixture input ツリーのマニフェストハッシュ.
    fixtures-run/generate_registry.py の fixture_hash と同一の算法:
    (相対パス, ファイル内容の sha256) の一覧をパス順に並べ, JSON 化して
    その sha256 を取る."""
    entries = []
    for dirpath, _, files in os.walk(base_dir):
        for name in sorted(files):
            p = os.path.join(dirpath, name)
            rel = os.path.relpath(p, base_dir)
            with open(p, "rb") as fh:
                h = hashlib.sha256(fh.read()).hexdigest()
            entries.append({"path": rel, "sha256": h})
    entries.sort(key=lambda e: e["path"])
    blob = json.dumps(entries, ensure_ascii=False, sort_keys=True).encode()
    return hashlib.sha256(blob).hexdigest(), len(entries)


def prepare_slot_workdir(slot, task, repo_root):
    """スロット独立初期コピーの生成と検証 (受け入れ確認 A5 の実物確認用).

    レジストリの slot.workdir (repo 相対) へ, task の fixture 正本
    (task.fixture_ref.id) を複写し, マニフェストハッシュがレジストリの
    fixture_manifest_sha256 と一致することを確認する. 既存の作業
    ディレクトリは削除してから複写する (前スロットの残存を持ち込まない).
    instruction の {slot_id} テンプレートを当該スロットで描画し,
    テンプレートの残存がないことも確認する.
    戻り値: 検証結果の dict. 不一致は ValueError."""
    src = os.path.join(repo_root, task["fixture_ref"]["id"])
    dst = os.path.join(repo_root, slot["workdir"])
    master_hash, master_n = fixture_manifest_sha256(src)
    expected = slot["fixture_manifest_sha256"]
    if master_hash != expected:
        raise ValueError(
            f"fixture master manifest mismatch for {slot['slot_id']}: "
            f"{master_hash} != registry {expected}")
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    copy_hash, copy_n = fixture_manifest_sha256(dst)
    if copy_hash != expected or copy_n != master_n:
        raise ValueError(
            f"slot workdir manifest mismatch for {slot['slot_id']}: "
            f"{copy_hash} ({copy_n} files) != registry {expected} "
            f"({master_n} files)")
    rendered = task["instruction"].replace("{slot_id}", slot["slot_id"])
    if "{slot_id}" in rendered:
        raise ValueError(f"unrendered template remains for "
                         f"{slot['slot_id']}")
    return {"slot_id": slot["slot_id"], "workdir": dst,
            "manifest_sha256": copy_hash, "n_files": copy_n,
            "instruction": rendered}


def run_tasks(runner, tasks, trials=1, sink=None):
    """タスク列 × 繰り返しを runner で回し, レコードを sink へ書く.
    実行順序は呼び出し側が決める（ランダム化・交互配置はタスクセット
    定義側の事項）. 戻り値はレコードのリスト."""
    records = []
    for task in tasks:
        for trial in range(1, trials + 1):
            rec = runner.run(task, trial=trial)
            records.append(rec)
            if sink is not None:
                sink.write(rec)
    return records

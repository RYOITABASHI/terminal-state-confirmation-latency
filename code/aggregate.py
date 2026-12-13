#!/usr/bin/env python3
"""実験B 集計プログラム（準備作業 P2）.

プロトコル v2（凍結版, 2026-12-11）の §3.1・§3.5・§5.5・§7 に基づく機械集計.
手作業の転記をしないための正本スクリプトであり, 本計測の実行は行わない
(入力データに対する集計のみ).

固定値（2026-12-11 著者決定. 既定値として埋め込み, CLI で上書き可能だが
本計測では固定値のまま使うこと）:
  τ（制限回収時間の期限）      = 30 分
  許容区間幅（95%CI 半幅の上限）= ±2 分
  回収達成率の時間閾値          = 5 分 (300 秒)
  許容失敗率（B3 達成率の下限） = 5% （達成率 >= 95%）

入力形式（共通ハーネス common_harness.py の JobRecord と同一スキーマ）:
  JSON ({"jobs": [...]} または配列そのもの) もしくは JSONL. 各レコード:
    job_id       str          ジョブ ID
    task_id      str          タスクセット内のタスク ID
    arm          "B1"|"B2"|"B3"
    trial        int          繰り返し番号
    t1           float        ハーネスがジョブを投入した時刻 (epoch 秒, 統一 T1)
    t2           float|null   実行主体側の完了時刻 (rollout task_complete, epoch 秒)
    t3           float|null   制御側で照合が初めて成功した時刻 (epoch 秒)
    turn_status  str|null     "completed"|"failed"|"interrupted"|...
    interrupted  bool         中断フラグ (turn_aborted で終端. §3.1 の直交フラグ)
    cancelled    bool         キャンセルされたか
    exec_failed  bool         ハーネスが §3.5 の規則で実行失敗と判定したか
    exec_count   int          実行回数 (2 以上は重複実行 = 状態6 の事象)
    obs_end      float|null   このジョブの観測終了時刻 (観測上限到達時刻)
    observed_until float|null 観測が途中で途切れた場合の最終観測時刻 (任意)
    terminal_state str|null   終端状態そのもの (任意フィールド. 2026-12-12
                              追加. 欠落した既存レコードは「不明」として
                              扱い, 状態3-Q には分類しない)

分類（§3.1. 中断は直交フラグとして分離し, 状態1〜6 は中断以外で数える）:
  状態1 完了し回収された / 状態2 完了したが観測終了まで未回収 /
  状態3 実行失敗 / 状態4 キャンセル / 状態5 完了時刻が不明 /
  状態6 重複実行（事象数. 他の状態と重なり得る）
  状態3 のうち terminal_state == "usage_limited" のものは, 独立サブ分類
  「状態3-Q（クォータ枯渇）」として状態3 の内数で区別する (§3.1・§5.9.
  他の失敗判定に優先する).
主解析の適格条件（§2.3）: 中断でなく, turn_status == "completed" かつ
  t2 が同定できるジョブ（検証失敗経路 = state=failed でも turn が
  completed で終わるジョブを含む）. あわせて §3.1 の分類と整合させる
  ため, 状態3（実行失敗. 状態3-Q を含む）・状態4（キャンセル）に
  分類されるジョブは適格としない（2026-12-12 の端ケース不整合の修正）.
主指標（§5.5）: 適格ジョブの制限回収時間 min(T3-T2, τ) を
  タスク×条件で平均し, タスク内差 (B3-B2) を等重み集約, 95%CI を出す.
  τ まで観測して未回収なら τ. 観測が τ 到達前に途切れたジョブ
  （途中打切り）は主集約から外し, 下限=観測済み時間・上限=τ の
  感度表示に回す（§3.5）.
回収達成率（§7.5・凍結時の決定）: 分母は適格分母（主解析と同じ母集団）,
  分子は閾値 (5分) 以内に回収された適格ジョブ. 中断は分母に入れず
  全投入分母側で別掲する.
"""
import argparse, json, math, sys

try:
    from scipy import stats as _stats
    def t_crit(df):
        return float(_stats.t.ppf(0.975, df))
except Exception:  # scipy が無い環境向けの t 分位点表（df 1..30, それ以上は 1.96）
    _T = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447,
          7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228, 11: 2.201, 12: 2.179,
          13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101,
          19: 2.093, 20: 2.086, 21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064,
          25: 2.060, 26: 2.056, 27: 2.052, 28: 2.048, 29: 2.045, 30: 2.042}
    def t_crit(df):
        return _T.get(df, 1.96)

TAU_MIN = 30.0            # τ（分）
ALLOW_HALF_MIN = 2.0      # 許容区間幅（分）
ACHIEVE_SEC = 300.0       # 回収達成率の時間閾値（秒）
ACHIEVE_PASS = 0.95       # B3 達成率の合格ライン
MAIN_PAIR = ("B3", "B2")  # 主比較: タスク内差 = B3 - B2


# ---------------------------------------------------------------- 入力変換
def load_jobs(path):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    try:
        data = json.loads(text)
        if isinstance(data, dict):
            return data.get("jobs") or data.get("rows") or []
        return data
    except json.JSONDecodeError:
        return [json.loads(l) for l in text.splitlines() if l.strip()]


def from_stage2(rows):
    """予備検証 第2弾の抽出行 ([MASKED]) を共通形式へ変換する.
    腕は B3 固定, T2 は候補(iii) task_complete, T3 は jobs.completed_at."""
    out = []
    for r in rows:
        out.append({
            "job_id": r["job_id"],
            "task_id": r.get("slot_id"),
            "arm": "B3",
            "trial": 1,
            "t1": r.get("T1_epoch_submit"),
            "t2": (r["t2_iii_ms"] / 1000.0) if r.get("t2_iii_ms") is not None else None,
            "t3": (r["t3_ms"] / 1000.0) if r.get("t3_ms") is not None else None,
            "turn_status": r.get("turn_status"),
            "interrupted": r.get("state") == "interrupted",
            "cancelled": False,
            # 検証失敗経路 (turn_status=completed, state=failed) は実行失敗にしない
            "exec_failed": r.get("state") == "failed" and r.get("turn_status") == "failed",
            "exec_count": 1,
            "obs_end": None,
            "observed_until": None,
        })
    return out


# ---------------------------------------------------------------- 分類
def classify(job):
    """§3.1 の分類. 戻り値: (主分類, 付帯フラグ dict).
    主分類: "interrupted" | 1..5 のいずれか. 状態6 は事象として別に数える.
    判定順序は §3.1 の分類の決定手順どおり: (1) 重複は事象フラグとして
    記録, (2) 中断フラグ, (3) 終端ステータスが usage_limited なら
    状態3-Q（flags["state3_q"]=True. 他の失敗判定に優先）, それ以外の
    実行失敗は状態3, (4) キャンセルは状態4, (5) T2 が同定できなければ
    状態5, (6) T3 の有無で状態1／状態2.
    terminal_state は任意フィールドであり, 欠落した既存レコードは
    「終端状態不明」として状態3-Q には分類しない（後方互換）."""
    flags = {"duplicate": (job.get("exec_count") or 1) > 1,
             "state3_q": False}
    if job.get("interrupted"):
        return "interrupted", flags
    if job.get("terminal_state") == "usage_limited":
        flags["state3_q"] = True
        return 3, flags
    if job.get("exec_failed"):
        return 3, flags
    if job.get("cancelled"):
        return 4, flags
    if job.get("t2") is None:
        # 完了時刻が不明. turn が completed で終わっているのに主 T2 が
        # 同定できない場合は「計測欠測」として区別して数える (§3.5).
        flags["measurement_missing"] = job.get("turn_status") == "completed"
        return 5, flags
    if job.get("t3") is not None:
        return 1, flags
    flags["mid_censored"] = _is_mid_censored(job)
    return 2, flags


def _obs_stop(job):
    """観測が実際に届いた最終時刻 (epoch 秒). 無ければ None."""
    cands = [v for v in (job.get("observed_until"), job.get("obs_end"))
             if v is not None]
    return min(cands) if cands else None


def _is_mid_censored(job):
    """T2 は既知だが, 観測が T2+τ より前に終わり未回収のままのジョブか."""
    if job.get("t3") is not None or job.get("t2") is None:
        return False
    stop = _obs_stop(job)
    if stop is None:
        return False
    return stop < job["t2"] + TAU_MIN * 60.0


def eligible(job):
    """主解析の適格条件 (§2.3): 中断でなく turn completed かつ T2 同定可.
    あわせて §3.1 の分類と整合させる: 状態3（実行失敗. 状態3-Q を含む）
    ・状態4（キャンセル）に分類されるジョブは, たとえ turn completed +
    T2 同定可でも主 estimand には入れない（端ケースの不整合の修正.
    2026-12-12）. 検証失敗経路のジョブは exec_failed が立たないため
    （A6 で実挙動を確認済み）適格のままである."""
    if job.get("interrupted") or job.get("cancelled") \
            or job.get("exec_failed"):
        return False
    if job.get("terminal_state") == "usage_limited":
        return False
    return (job.get("turn_status") == "completed"
            and job.get("t2") is not None)


def restricted_minutes(job, tau_min=TAU_MIN):
    """適格ジョブの制限回収時間 (分). 戻り値: (値 or None, 扱い).
    扱い: "recovered" | "capped_at_tau" | "mid_censored" | "data_error"."""
    t2, t3 = job["t2"], job.get("t3")
    if t3 is not None:
        if t3 < t2:
            return None, "data_error"
        return min((t3 - t2) / 60.0, tau_min), "recovered"
    stop = _obs_stop(job)
    if stop is not None and stop >= t2 + tau_min * 60.0:
        return tau_min, "capped_at_tau"
    return None, "mid_censored"


# ---------------------------------------------------------------- 集計
def _mean(xs):
    return sum(xs) / len(xs) if xs else None


def _median(xs):
    if not xs:
        return None
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2.0


def aggregate(jobs, tau_min=TAU_MIN, allow_half_min=ALLOW_HALF_MIN,
              achieve_sec=ACHIEVE_SEC):
    arms = sorted({j["arm"] for j in jobs})
    tasks = sorted({j["task_id"] for j in jobs})

    # --- 分類（全投入分母）
    classified = []
    for j in jobs:
        cls, flags = classify(j)
        classified.append((j, cls, flags))
    state_counts = {k: 0 for k in (1, 2, 3, 4, 5)}
    n_interrupted = 0
    n_duplicate_events = 0
    n_measurement_missing = 0
    n_state3_q = 0
    for _j, cls, flags in classified:
        if cls == "interrupted":
            n_interrupted += 1
        else:
            state_counts[cls] += 1
            if flags.get("measurement_missing"):
                n_measurement_missing += 1
            if flags.get("state3_q"):
                n_state3_q += 1
        if flags.get("duplicate"):
            n_duplicate_events += 1
    classification = {
        "total_submitted": len(jobs),
        "state1_recovered": state_counts[1],
        "state2_unrecovered": state_counts[2],
        "state3_exec_failed": state_counts[3],
        "state3q_within_state3": n_state3_q,
        "state4_cancelled": state_counts[4],
        "state5_t2_unknown": state_counts[5],
        "state6_duplicate_events": n_duplicate_events,
        "measurement_missing_within_state5": n_measurement_missing,
        "interrupted_separate": n_interrupted,
        "interrupted_rate": (n_interrupted / len(jobs)) if jobs else None,
    }

    # --- 腕別の適格・達成率・実行区間
    per_arm = {}
    for arm in arms:
        aj = [j for j in jobs if j["arm"] == arm]
        elig = [j for j in aj if eligible(j)]
        achieved, rate_indeterminate = 0, 0
        for j in elig:
            if j.get("t3") is not None:
                if j["t3"] - j["t2"] <= achieve_sec:
                    achieved += 1
            else:
                stop = _obs_stop(j)
                if stop is not None and stop >= j["t2"] + achieve_sec:
                    pass  # 閾値まで観測して未回収 = 未達成
                elif stop is None:
                    pass  # 観測終了情報なし. 未回収として未達成に数える
                else:
                    rate_indeterminate += 1  # 閾値前に観測が途切れた
        denom = len(elig) - rate_indeterminate
        exec_intervals = [(j["t2"] - j["t1"]) / 60.0 for j in aj
                          if j.get("t2") is not None and j.get("t1") is not None
                          and not j.get("interrupted")]
        per_arm[arm] = {
            "submitted": len(aj),
            "interrupted": sum(1 for j in aj if j.get("interrupted")),
            "eligible": len(elig),
            "achievement_rate": (achieved / denom) if denom else None,
            "achievement_numerator": achieved,
            "achievement_denominator": denom,
            "achievement_indeterminate": rate_indeterminate,
            "t1_t2_mean_min": _mean(exec_intervals),
            "t1_t2_median_min": _median(exec_intervals),
        }

    # --- 主指標: タスク×条件の平均 → タスク内差 → 等重み集約
    sensitivity = []       # 途中打切りの感度表示 (下限, 上限)
    data_errors = []
    cell = {}              # (task, arm) -> [制限回収時間]
    for j in jobs:
        if not eligible(j):
            continue
        val, kind = restricted_minutes(j, tau_min)
        if kind == "mid_censored":
            stop = _obs_stop(j)
            lower = (max(0.0, (stop - j["t2"]) / 60.0)
                     if stop is not None else None)
            sensitivity.append({"job_id": j["job_id"], "task_id": j["task_id"],
                                "arm": j["arm"], "lower_min": lower,
                                "upper_min": tau_min})
        elif kind == "data_error":
            data_errors.append(j["job_id"])
        else:
            cell.setdefault((j["task_id"], j["arm"]), []).append(val)

    def paired(arm_hi, arm_lo):
        diffs, missing = [], []
        for t in tasks:
            a = cell.get((t, arm_hi))
            b = cell.get((t, arm_lo))
            if a and b:
                diffs.append({"task_id": t, "diff_min": _mean(a) - _mean(b),
                              "n_hi": len(a), "n_lo": len(b)})
            else:
                missing.append({"task_id": t,
                                "reason": f"no usable eligible jobs "
                                          f"({arm_hi}={len(a or [])}, "
                                          f"{arm_lo}={len(b or [])})"})
        return diffs, missing

    def summarize(diffs):
        vals = [d["diff_min"] for d in diffs]
        n = len(vals)
        if n == 0:
            return {"n_tasks": 0, "mean_diff_min": None, "ci95": None,
                    "half_width_min": None}
        m = _mean(vals)
        if n < 2:
            return {"n_tasks": n, "mean_diff_min": m, "ci95": None,
                    "half_width_min": None}
        var = sum((v - m) ** 2 for v in vals) / (n - 1)
        se = math.sqrt(var) / math.sqrt(n)
        half = t_crit(n - 1) * se
        return {"n_tasks": n, "mean_diff_min": m,
                "ci95": [m - half, m + half], "half_width_min": half}

    hi, lo = MAIN_PAIR
    main_diffs, main_missing = paired(hi, lo)
    main = summarize(main_diffs)
    if main["ci95"] is None:
        judgment = "not_computable"
    elif main["half_width_min"] > allow_half_min:
        judgment = "insufficient_precision"  # 精度不足のため判定保留 (§5.5)
    elif main["ci95"][1] < 0:
        judgment = "h1_supported"
    else:
        judgment = "h1_not_supported"

    exploratory = {}
    for a in arms:
        for b in arms:
            if a >= b or (a, b) == MAIN_PAIR:
                continue
            d, miss = paired(a, b)
            exploratory[f"{a}-{b}"] = {"summary": summarize(d),
                                       "noncomputable_tasks": miss}

    b3 = per_arm.get("B3", {})
    return {
        "fixed_values": {"tau_min": tau_min,
                         "allow_half_width_min": allow_half_min,
                         "achievement_threshold_sec": achieve_sec,
                         "achievement_pass_line": ACHIEVE_PASS},
        "classification": classification,
        "per_arm": per_arm,
        "main_comparison": {
            "pair": f"{hi}-{lo}",
            "per_task_diff": main_diffs,
            "noncomputable_tasks": main_missing,
            "summary": main,
            "judgment": judgment,
            "b3_achievement_pass": (
                None if b3.get("achievement_rate") is None
                else b3["achievement_rate"] >= ACHIEVE_PASS),
        },
        "exploratory_comparisons": exploratory,
        "mid_censored_sensitivity": sensitivity,
        "data_errors": data_errors,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="実験B 集計 (プロトコル v2 §5.5/§7)")
    ap.add_argument("input", help="共通形式 JSON/JSONL")
    ap.add_argument("--stage2", action="store_true",
                    help="入力を予備検証 第2弾の抽出行形式として変換する")
    ap.add_argument("--tau-min", type=float, default=TAU_MIN)
    ap.add_argument("--allow-half-min", type=float, default=ALLOW_HALF_MIN)
    ap.add_argument("--achieve-sec", type=float, default=ACHIEVE_SEC)
    ap.add_argument("--out", help="結果 JSON の出力先 (省略時は stdout のみ)")
    args = ap.parse_args(argv)

    jobs = load_jobs(args.input)
    if args.stage2:
        jobs = from_stage2(jobs)
    result = aggregate(jobs, tau_min=args.tau_min,
                       allow_half_min=args.allow_half_min,
                       achieve_sec=args.achieve_sec)
    text = json.dumps(result, ensure_ascii=False, indent=1)
    print(text)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

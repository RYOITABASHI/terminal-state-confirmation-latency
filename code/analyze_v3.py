#!/usr/bin/env python3
"""実験B 主解析スクリプト（プロトコル v3 対応・予行演習で検証）.

プロトコル v3（protocol/experiment-protocol-v3-draft.md）の §5.6・§7 に
基づく機械集計. aggregate.py は v2 仕様（主比較 B3-B2, 判定は半幅 ±2分
ゲート + CI 上限<0）のため, v3 では本スクリプトを使う.

v3 の要点:
  主比較ペア   : B3 - B2B（同一基盤 ACL. B2R は参照条件で主判定に使わない）
  主 estimand  : タスク内差（制限回収時間 min(T3-T2, τ=30分) の平均の差）
                 を等重み集約した 12タスク平均差
  主区間法     : 対応のある t 区間（自由度 = 対応タスク数 - 1. 12タスクで 11）
  結果の提示   : 推定中心（R6 で旧 -δ 境界ベースの判定規則を撤回）.
                 支持／除外／保留の判定は行わず, 主推定対象の点推定値と
                 95%区間, 区間が 0 を含むかどうかを提示する. 推定値が
                 正の場合は悪化の可能性として別記する. 効果量・照会
                 負荷・両腕の失敗率を併記する（§5.6）. δ=1分は旧運用
                 との実務的参照尺度として, 区間との位置関係を記述する
                 ためにのみ保持し, 判定には使わない
  達成率       : 副次・記述指標（§7.5. 合否ラインは置かない）. 閾値 5分,
                 適格分母. 区間はタスク単位クラスタ・ブートストラップ
  感度境界     : §7.4. 途中打切り・計測欠測のジョブを区間値の両極端に
                 置いた場合の主 estimand の範囲と, 両極端それぞれの
                 点推定値・95%区間を併記する. 主区間の符号（正負）
                 または 0 を含むかどうかが極端配置で変わらないかを
                 確認する（R7 の感度確認の基準）
  表データ     : 原稿 Table 2（タスク別主比較）/ Table 3（全投入台帳の
                 条件別内訳）/ Table 4（実行区間）/ Table 5（運用コスト,
                 照会ログ由来）/ Figure 2（試行単位の制限回収時間）を
                 1つの JSON に出す

入力:
  レコード JSON/JSONL（共通ハーネスの記録形式. arm は v3 の条件コード
  B2B／B2R／B3）. 照会ログ JSONL（任意）: job_id / scheduled / started /
  response_ok / failed / observed_state / observed_terminal / cpu_sec.
"""
import argparse, json, math, os, random, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aggregate import (classify, eligible, restricted_minutes,  # noqa: E402
                       load_jobs, t_crit, _mean, _median)

TAU_MIN = 30.0
DELTA_MIN = 1.0            # δ（旧運用との実務的参照尺度. J-V1 で確定し
                           # R6 で主判定への適用を取り消した. 本スクリプト
                           # では記述的な位置関係の提示にのみ使う）
ACHIEVE_SEC = 300.0        # 達成率の閾値 5分（§7.5）
MAIN_PAIR = ("B3", "B2B")  # 主比較: タスク内差 = B3 - B2B
BOOTSTRAP_SEED = 20261211
BOOTSTRAP_REPS = 2000


# ---------------------------------------------------------------- 照会ログ
def load_poll_log(path):
    entries = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                entries.append(json.loads(line))
    return entries


# ---------------------------------------------------------------- 部品
def cell_values(jobs, tau_min=TAU_MIN):
    """(task, arm) -> 制限回収時間（分）のリストと, 振り分けの内訳.
    途中打切り・データエラーは値に入れず別に返す（aggregate と同じ規則）."""
    cells, mid_censored, data_errors = {}, [], []
    for j in jobs:
        if not eligible(j):
            continue
        val, kind = restricted_minutes(j, tau_min)
        if kind == "mid_censored":
            stop = None
            cands = [v for v in (j.get("observed_until"), j.get("obs_end"))
                     if v is not None]
            if cands:
                stop = min(cands)
            lower = (max(0.0, (stop - j["t2"]) / 60.0)
                     if stop is not None else 0.0)
            mid_censored.append({"job_id": j["job_id"],
                                 "task_id": j["task_id"], "arm": j["arm"],
                                 "lower_min": lower, "upper_min": tau_min})
        elif kind == "data_error":
            data_errors.append(j["job_id"])
        else:
            cells.setdefault((j["task_id"], j["arm"]), []).append(val)
    return cells, mid_censored, data_errors


def measurement_missing(jobs):
    """計測欠測: 中断・キャンセル・実行失敗でなく turn completed なのに
    主 T2 が同定できないジョブ（§3.1. 状態5 の内数として区別する）."""
    out = []
    for j in jobs:
        if (not j.get("interrupted") and not j.get("cancelled")
                and not j.get("exec_failed")
                and j.get("turn_status") == "completed"
                and j.get("t2") is None):
            out.append({"job_id": j["job_id"], "task_id": j["task_id"],
                        "arm": j["arm"], "lower_min": 0.0,
                        "upper_min": TAU_MIN})
    return out


def paired_diffs(cells, tasks, hi, lo):
    diffs, missing = [], []
    for t in tasks:
        a, b = cells.get((t, hi)), cells.get((t, lo))
        if a and b:
            diffs.append({"task_id": t, "diff_min": _mean(a) - _mean(b),
                          "n_hi": len(a), "n_lo": len(b)})
        else:
            missing.append({"task_id": t,
                            "reason": f"no usable eligible jobs "
                                      f"({hi}={len(a or [])}, "
                                      f"{lo}={len(b or [])})"})
    return diffs, missing


def t_interval(vals):
    n = len(vals)
    if n == 0:
        return {"n": 0, "mean": None, "ci95": None, "half_width_min": None}
    m = _mean(vals)
    if n < 2:
        return {"n": n, "mean": m, "ci95": None, "half_width_min": None}
    var = sum((v - m) ** 2 for v in vals) / (n - 1)
    half = t_crit(n - 1) * math.sqrt(var) / math.sqrt(n)
    return {"n": n, "mean": m, "ci95": [m - half, m + half],
            "half_width_min": half}


def ci_status(ci):
    """区間の位置づけ: "negative"（全体が負）| "positive"（全体が正）|
    "includes_zero"（0 を含む）. CI が無ければ None."""
    if ci is None:
        return None
    lo, hi = ci
    if hi < 0:
        return "negative"
    if lo > 0:
        return "positive"
    return "includes_zero"


def present_main(summary, sens=None, delta_min=DELTA_MIN):
    """§5.6 の結果提示（R6 の推定中心の定式化）. 支持／除外／保留の
    判定は行わない. 主推定対象の点推定値と95%区間, 区間が 0 を含むか
    どうか, 推定値が正の場合の悪化の別記, 感度境界での符号／0 包含の
    安定性, δ との位置関係（記述のみ）を構造化して返す."""
    if summary["ci95"] is None:
        return {"status": "not_computable",
                "estimand_mean_diff_min": summary["mean"],
                "ci95": None, "half_width_min": summary["half_width_min"],
                "n_tasks": summary["n"],
                "df": (summary["n"] - 1 if summary["n"] else None),
                "interval_status": None, "ci_includes_zero": None,
                "worsening_noted": bool(summary["mean"] is not None
                                         and summary["mean"] > 0),
                "delta_reference": None, "sensitivity": None}
    lo, hi = summary["ci95"]
    status = ci_status(summary["ci95"])
    out = {"status": "presented",
           "estimand_mean_diff_min": summary["mean"],
           "ci95": summary["ci95"],
           "half_width_min": summary["half_width_min"],
           "n_tasks": summary["n"],
           "df": (summary["n"] - 1 if summary["n"] else None),
           "interval_status": status,
           "ci_includes_zero": status == "includes_zero",
           "worsening_noted": bool(summary["mean"] is not None
                                    and summary["mean"] > 0),
           "delta_reference": {
               "delta_min": delta_min,
               "role": "descriptive reference scale only (R6): the "
                       "position of the interval relative to -delta "
                       "may be described, but no judgment of benefit "
                       "is derived from it",
               "ci_position_vs_minus_delta": (
                   "entirely_below" if hi < -delta_min else
                   "entirely_above" if lo > -delta_min else
                   "straddles")},
           "sensitivity": None}
    if sens is not None:
        out["sensitivity"] = {
            "estimand_range_min": sens.get("estimand_range_min"),
            "sign_or_zero_stable": sens.get("sign_or_zero_stable"),
            "note": ("per §5.6/§7.4: whether the sign of the main "
                     "interval, or whether it includes zero, changes "
                     "under the extreme placements of the sensitivity "
                     "bounds; None means indeterminate")}
    return out


def sensitivity_bounds(cells, tasks, affected, hi, lo):
    """§7.4 の感度境界: 途中打切り・計測欠測のジョブを区間値の両極端に
    置いた場合の主 estimand（タスク内差の等重み平均）の取り得る範囲と,
    両極端それぞれの点推定値・95%区間（§5.6 の併記形式）."""
    by_cell = {}
    for a in affected:
        by_cell.setdefault((a["task_id"], a["arm"]), []).append(a)
    lo_diffs, hi_diffs, used = [], [], 0
    for t in tasks:
        a_hi, a_lo = cells.get((t, hi)), cells.get((t, lo))
        if not a_hi or not a_lo:
            continue
        used += 1
        aff_hi = by_cell.get((t, hi), [])
        aff_lo = by_cell.get((t, lo), [])

        def mean_at(vals, affs, at_min):
            if not affs:
                return _mean(vals)
            extra = [a["lower_min"] if at_min else a["upper_min"]
                     for a in affs]
            return (sum(vals) + sum(extra)) / (len(vals) + len(extra))

        lo_diffs.append(mean_at(a_hi, aff_hi, True)
                        - mean_at(a_lo, aff_lo, False))
        hi_diffs.append(mean_at(a_hi, aff_hi, False)
                        - mean_at(a_lo, aff_lo, True))
    if not lo_diffs:
        return {"estimand_range_min": None, "n_tasks_used": 0,
                "at_lower_extreme": None, "at_upper_extreme": None,
                "n_affected_jobs": len(affected)}
    return {"estimand_range_min": [_mean(lo_diffs), _mean(hi_diffs)],
            "n_tasks_used": used,
            "at_lower_extreme": t_interval(lo_diffs),
            "at_upper_extreme": t_interval(hi_diffs),
            "n_affected_jobs": len(affected)}


def achievement(jobs, arm, achieve_sec=ACHIEVE_SEC):
    """§7.5 達成率（副次・記述）: 適格分母, 閾値以内回収の割合.
    区間はタスク単位クラスタ・ブートストラップ. 全成功で区間が張り付く
    場合はその旨と, タスク単位の要約に基づく片側下限を併記する."""
    per_task = {}
    n_data_error = 0
    for j in jobs:
        if j["arm"] != arm or not eligible(j):
            continue
        if j.get("t3") is not None and j["t3"] < j["t2"]:
            # T3<T2 のデータエラーは達成にも未達成にも数えない
            # （主解析側の data_error と同じ扱いに揃える. 予行演習で検出）
            n_data_error += 1
            continue
        d = per_task.setdefault(j["task_id"], {"ach": 0, "den": 0,
                                               "indet": 0})
        if j.get("t3") is not None:
            d["den"] += 1
            if j["t3"] - j["t2"] <= achieve_sec:
                d["ach"] += 1
        else:
            cands = [v for v in (j.get("observed_until"), j.get("obs_end"))
                     if v is not None]
            stop = min(cands) if cands else None
            if stop is not None and stop >= j["t2"] + achieve_sec:
                d["den"] += 1        # 閾値まで観測して未回収 = 未達成
            elif stop is None:
                d["den"] += 1        # 観測終了情報なし. 未達成に数える
            else:
                d["indet"] += 1      # 閾値前に観測が途切れた
    den = sum(d["den"] for d in per_task.values())
    ach = sum(d["ach"] for d in per_task.values())
    indet = sum(d["indet"] for d in per_task.values())
    rate = (ach / den) if den else None
    out = {"arm": arm, "numerator": ach, "denominator": den,
           "indeterminate": indet, "data_errors_excluded": n_data_error,
           "rate": rate,
           "cluster_bootstrap_ci95": None, "ci_note": None,
           "one_sided_lower_from_task_summary": None}
    task_pairs = [(d["ach"], d["den"]) for d in per_task.values()
                  if d["den"] > 0]
    if len(task_pairs) >= 2 and rate is not None:
        rng = random.Random(BOOTSTRAP_SEED)
        reps = []
        for _ in range(BOOTSTRAP_REPS):
            sample = [task_pairs[rng.randrange(len(task_pairs))]
                      for _ in task_pairs]
            td = sum(x[1] for x in sample)
            if td:
                reps.append(sum(x[0] for x in sample) / td)
        reps.sort()
        out["cluster_bootstrap_ci95"] = [
            reps[int(0.025 * len(reps))], reps[int(0.975 * len(reps))]]
        if rate == 1.0:
            out["ci_note"] = ("all trials achieved; cluster bootstrap "
                              "interval is degenerate at 1.0 and carries "
                              "no information (per protocol §7.5)")
            rates = [a / d for a, d in task_pairs]
            m = _mean(rates)
            if len(rates) >= 2:
                var = sum((v - m) ** 2 for v in rates) / (len(rates) - 1)
                se = math.sqrt(var) / math.sqrt(len(rates))
                # 片側下限（タスク単位の要約に基づく）. t_crit は両側
                # 97.5% 点しか持たないため, 片側 95% の代わりに保守的に
                # 両側点を使う（下限は低めに出る. 実装上の選択として明記）
                out["one_sided_lower_from_task_summary"] = (
                    m - t_crit(len(rates) - 1) * se)
    return out


# ---------------------------------------------------------------- 本体
def analyze(jobs, poll_entries=None, delta_min=DELTA_MIN,
            tau_min=TAU_MIN, achieve_sec=ACHIEVE_SEC):
    arms = sorted({j["arm"] for j in jobs})
    tasks = sorted({j["task_id"] for j in jobs})
    hi, lo = MAIN_PAIR
    cells, mid_censored, data_errors = cell_values(jobs, tau_min)
    mmiss = measurement_missing(jobs)

    # --- Table 2: タスク別主比較
    table2_rows = []
    for t in tasks:
        row = {"task_id": t}
        for arm in arms:
            vals = cells.get((t, arm), [])
            row[arm] = {"n_eligible": len(vals), "mean_min": _mean(vals),
                        "median_min": _median(vals),
                        "max_min": max(vals) if vals else None}
        a, b = cells.get((t, hi)), cells.get((t, lo))
        row["paired_diff_min"] = (_mean(a) - _mean(b)) if a and b else None
        table2_rows.append(row)
    diffs, missing = paired_diffs(cells, tasks, hi, lo)
    main_summary = t_interval([d["diff_min"] for d in diffs])

    # --- Table 3: 条件別の全投入台帳内訳
    table3 = {}
    for arm in arms:
        aj = [j for j in jobs if j["arm"] == arm]
        counts = {k: 0 for k in (1, 2, 3, 4, 5)}
        n_int = n_dup = n_mm = n_q = 0
        for j in aj:
            cls, flags = classify(j)
            if cls == "interrupted":
                n_int += 1
            else:
                counts[cls] += 1
                if flags.get("measurement_missing"):
                    n_mm += 1
                if flags.get("state3_q"):
                    n_q += 1
            if flags.get("duplicate"):
                n_dup += 1
        n = len(aj)
        entry = {"submitted": n,
                 "state1_recovered": counts[1],
                 "state2_unrecovered": counts[2],
                 "state3_exec_failed": counts[3],
                 "state3q_quota_within_state3": n_q,
                 "state4_cancelled": counts[4],
                 "state5_t2_unknown": counts[5],
                 "state6_duplicate_events": n_dup,
                 "measurement_missing_within_state5": n_mm,
                 "interrupted_separate": n_int}
        entry["proportions"] = {
            k: (v / n if n else None)
            for k, v in entry.items() if k != "submitted"}
        # 全投入分母での τ 以内回収割合（§7.4 の併記）
        within = sum(1 for j in aj
                     if j.get("t2") is not None and j.get("t3") is not None
                     and 0 <= j["t3"] - j["t2"] <= tau_min * 60.0)
        entry["within_tau_of_all_submitted"] = {
            "numerator": within, "denominator": n,
            "rate": (within / n) if n else None}
        table3[arm] = entry

    # --- Table 4: 実行区間 T1→T2（タスク別）
    table4_rows = []
    for t in tasks:
        row = {"task_id": t}
        means = {}
        for arm in arms:
            vals = [(j["t2"] - j["t1"]) / 60.0 for j in jobs
                    if j["task_id"] == t and j["arm"] == arm
                    and j.get("t2") is not None
                    and not j.get("interrupted")]
            row[arm] = {"n": len(vals), "mean_min": _mean(vals),
                        "median_min": _median(vals)}
            means[arm] = _mean(vals)
        row["diff_mean_min"] = (means[hi] - means[lo]
                                if means.get(hi) is not None
                                and means.get(lo) is not None else None)
        table4_rows.append(row)

    # --- 達成率（副次・記述. §7.5）
    achieve = {arm: achievement(jobs, arm, achieve_sec) for arm in arms}

    # --- 感度境界（§7.4）: 途中打切り + 計測欠測を両極端に置く
    affected = ([{**m, "kind": "mid_censored"} for m in mid_censored]
                + [{**m, "kind": "measurement_missing"} for m in mmiss])
    sens = sensitivity_bounds(cells, tasks, affected, hi, lo)
    # 感度確認（R7 の基準）: 主区間の符号（正負）または 0 を含むかどうかが
    # 両極端の配置でも変わらないか. 極端側の区間が算出不能なら不定 (None).
    main_status = ci_status(main_summary["ci95"])
    sens["main_interval_status"] = main_status
    sens["sign_or_zero_stable"] = None
    if main_status is not None \
            and sens.get("at_lower_extreme") is not None \
            and sens.get("at_upper_extreme") is not None:
        ext = [ci_status(sens["at_lower_extreme"]["ci95"]),
               ci_status(sens["at_upper_extreme"]["ci95"])]
        if all(s is not None for s in ext):
            sens["sign_or_zero_stable"] = all(s == main_status
                                              for s in ext)

    # --- Figure 2: 試行単位の制限回収時間
    figure2 = {}
    for arm in arms:
        pts = []
        for j in jobs:
            if j["arm"] != arm or not eligible(j):
                continue
            val, kind = restricted_minutes(j, tau_min)
            if val is not None:
                pts.append({"job_id": j["job_id"], "task_id": j["task_id"],
                            "restricted_min": val,
                            "capped_at_tau": kind == "capped_at_tau"})
        figure2[arm] = pts

    # --- Table 5: 運用コスト（照会ログ由来）
    table5 = None
    if poll_entries is not None:
        table5 = {}
        by_job = {}
        for e in poll_entries:
            by_job.setdefault(e["job_id"], []).append(e)
        for arm in arms:
            aj = [j for j in jobs if j["arm"] == arm]
            ents = [e for j in aj for e in by_job.get(j["job_id"], [])]
            n_failed = sum(1 for e in ents if e.get("failed"))
            counts = [len(by_job.get(j["job_id"], [])) for j in aj]
            table5[arm] = {
                "total_polls": len(ents),
                "failed_polls": n_failed,
                "poll_failure_rate": (n_failed / len(ents)) if ents else None,
                "polls_per_job_mean": _mean([c for c in counts if c > 0]),
                "jobs_with_poll_log": sum(1 for c in counts if c > 0),
                "cpu_sec_total": sum(e.get("cpu_sec") or 0.0 for e in ents),
                "cpu_sec_per_job_mean": (
                    _mean([sum(e.get("cpu_sec") or 0.0
                                for e in by_job.get(j["job_id"], []))
                           for j in aj if by_job.get(j["job_id"])])
                    ),
            }
        # 付随パネル: ジョブ単位の照会回数 × 回収遅延（B2B）
        panel = []
        for j in jobs:
            if j["arm"] != lo:
                continue
            val, _kind = (restricted_minutes(j, tau_min)
                          if eligible(j) else (None, None))
            panel.append({"job_id": j["job_id"], "task_id": j["task_id"],
                          "poll_count": len(by_job.get(j["job_id"], [])),
                          "restricted_min": val})
        table5["per_job_panel_" + lo] = panel

    # --- 結果の提示（§5.6. R6 の推定中心の定式化）: 主推定対象と95%区間
    # を提示し, 効果量の解釈材料として照会負荷・両腕の失敗率・達成率を
    # 併記する. 支持／除外／保留の判定は行わない.
    presentation = present_main(main_summary, sens, delta_min)
    presentation["reported_alongside"] = {
        "failure_proportion_by_arm": {
            arm: table3[arm]["proportions"]["state3_exec_failed"]
            for arm in arms},
        "state3q_proportion_by_arm": {
            arm: table3[arm]["proportions"][
                "state3q_quota_within_state3"]
            for arm in arms},
        "achievement_rate_by_arm": {
            arm: achieve[arm]["rate"] for arm in arms},
        "poll_load": (None if table5 is None else {
            arm: {"total_polls": table5[arm]["total_polls"],
                  "poll_failure_rate": table5[arm]["poll_failure_rate"],
                  "cpu_sec_total": table5[arm]["cpu_sec_total"]}
            for arm in arms if isinstance(table5.get(arm), dict)}),
    }

    return {
        "fixed_values": {"tau_min": tau_min,
                         "delta_reference_min": delta_min,
                         "delta_role": "descriptive reference only "
                                       "(R6); not used for judgment",
                         "achievement_threshold_sec": achieve_sec,
                         "main_pair": f"{hi}-{lo}"},
        "main_comparison": {
            "per_task_diff": diffs, "noncomputable_tasks": missing,
            "summary": {"n_tasks": main_summary["n"],
                        "mean_diff_min": main_summary["mean"],
                        "ci95": main_summary["ci95"],
                        "half_width_min": main_summary["half_width_min"],
                        "df": (main_summary["n"] - 1
                               if main_summary["n"] else None)},
            "presentation": presentation},
        "table2_per_task": table2_rows,
        "table3_population_by_arm": table3,
        "table4_execution_interval": table4_rows,
        "table5_operational_cost": table5,
        "figure2_trial_values": figure2,
        "achievement_secondary": achieve,
        "sensitivity_bounds": sens,
        "mid_censored_jobs": mid_censored,
        "measurement_missing_jobs": mmiss,
        "data_errors": data_errors,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="実験B 主解析 (プロトコル v3)")
    ap.add_argument("input", help="共通形式 JSON/JSONL（本計測レコード）")
    ap.add_argument("--poll-log", help="照会ログ JSONL（Table 5 用. 任意）")
    ap.add_argument("--delta-min", type=float, default=DELTA_MIN,
                    help="δ（記述的な参照尺度. 判定には使わない. R6）")
    ap.add_argument("--tau-min", type=float, default=TAU_MIN)
    ap.add_argument("--achieve-sec", type=float, default=ACHIEVE_SEC)
    ap.add_argument("--out", help="結果 JSON の出力先（省略時は stdout のみ）")
    args = ap.parse_args(argv)

    jobs = load_jobs(args.input)
    polls = load_poll_log(args.poll_log) if args.poll_log else None
    result = analyze(jobs, polls, delta_min=args.delta_min,
                     tau_min=args.tau_min, achieve_sec=args.achieve_sec)
    text = json.dumps(result, ensure_ascii=False, indent=1)
    print(text)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

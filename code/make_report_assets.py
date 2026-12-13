#!/usr/bin/env python3
"""実験B ポストラン図表生成（プロトコル v3・原稿 §5 の設計注記対応）.

主解析（drills/analyze_v3.py）の出力 JSON と補助入力から, 原稿の
Table 2〜5 と Figure 1〜5（§5 の設計注記の番号）を生成する.

  Table 2  タスク別主比較            <- analysis.table2_per_task
                                        + main_comparison（脚注行）
  Table 3  全投入台帳の条件別内訳    <- analysis.table3_population_by_arm
  Table 4  実行区間 T1→T2            <- analysis.table4_execution_interval
  Table 5  運用コスト                <- analysis.table5_operational_cost
                                        （+ ジョブ単位パネルの CSV）
  Figure 1 対応差プロット            <- main_comparison.per_task_diff
                                        + figure2_trial_values（反復の広がり）
                                        + main_comparison.summary（要約ダイヤ）
  Figure 2 試行単位の制限回収時間    <- analysis.figure2_trial_values
  Figure 3 感度曲線（Δ 依存）        <- 予備評価 summary.json（実測点
                                        1/5/30/60秒）+ 主解析（30秒・
                                        900秒の実測点）+ 感度ラン基礎ログ
                                        の間引き導出（遅延のみ・推定.
                                        §5.7: 基礎ログは主ランと分離した
                                        感度ランの全照会ログ）
  Figure 4 段階別遅延                <- 別抽出の段階別遅延 JSON
                                        （T2/T3/T4a/T4b. 本計測レコード
                                        には含まれないため任意入力.
                                        無ければ生成をスキップし理由を残す）
  Figure 5 ベースライン・ドットプロット
                                     <- 凍結ベースライン再計算 JSON の
                                        9件個別値

Table 6 は実験C の表であり, 本パイプラインの対象外（原稿 §5.8.
実験C の集計は別途）.

使い方:
  python3 drills/make_report_assets.py \
    --analysis <analysis-result.json> \
    --records  <本計測レコード.jsonl> \
    --poll-log <照会ログ.jsonl> \
    --prelim-summary [MASKED] \
    --baseline 07_quantitative-comparisons/recalculated-baseline-4timepoints-20261130.json \
    --registry [MASKED] \
    [--thin-records <感度ランレコード.jsonl> \
     --thin-poll-log <感度ラン照会ログ.jsonl>] \
    [--staged <段階別遅延.json>] \
    --outdir <出力先>

出力: <outdir>/tables/{table2..5}.md + .csv, tables-all.md,
      <outdir>/figures/figure{1..5}-*.{svg,pdf,png},
      <outdir>/data/*.csv（図の元データ）,
      <outdir>/results-summary.md（本文反映用の主要数値）,
      <outdir>/assets-manifest.json（入力ハッシュ・生成物・スキップ理由）
"""
import argparse, csv, hashlib, io, json, math, os, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common_harness import derive_t3_from_poll_log  # noqa: E402

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Polygon  # noqa: E402

plt.rcParams.update({
    "font.family": "Liberation Sans",
    "font.size": 8,
    "axes.titlesize": 9,
    "axes.labelsize": 8,
    "xtick.labelsize": 7.5,
    "ytick.labelsize": 7.5,
    "legend.fontsize": 7.5,
    "axes.edgecolor": "#444444",
    "axes.linewidth": 0.7,
    "xtick.color": "#444444",
    "ytick.color": "#444444",
    "text.color": "#1a1a1a",
    "axes.labelcolor": "#1a1a1a",
    "svg.fonttype": "none",
})
ACCENT = "#46637f"      # 限定色（アーキテクチャ図のアクセントと同系）
GREY = "#8a8a8a"
LIGHT = "#c9d4e0"
TAU_MIN = 30.0


def sha256_of(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def load_jsonl(path):
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def fmt(x, digits=3):
    if x is None:
        return "—"
    return f"{x:.{digits}f}"


def fmt_pct(x, digits=1):
    if x is None:
        return "—"
    return f"{100.0 * x:.{digits}f}%"


def write_csv(path, header, rows):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)


def save_fig(fig, outdir, name):
    paths = {}
    for ext in ("svg", "pdf", "png"):
        p = os.path.join(outdir, f"{name}.{ext}")
        fig.savefig(p, dpi=200 if ext == "png" else None,
                    bbox_inches="tight")
        paths[ext] = p
    plt.close(fig)
    return paths


# ---------------------------------------------------------------- Table 2
def table2(analysis, strata):
    rows = analysis["table2_per_task"]
    mc = analysis["main_comparison"]
    lines = ["| Task | Stratum | B2B n | B2B mean | B2B median | B2B max "
             "| B3 n | B3 mean | B3 median | B3 max | Paired diff (B3 − B2B) |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    csv_rows = []
    for r in rows:
        b, c = r.get("B2B") or {}, r.get("B3") or {}
        st = strata.get(r["task_id"], "")
        lines.append(
            f"| {r['task_id']} | {st} | {b.get('n_eligible', 0)} "
            f"| {fmt(b.get('mean_min'))} | {fmt(b.get('median_min'))} "
            f"| {fmt(b.get('max_min'))} | {c.get('n_eligible', 0)} "
            f"| {fmt(c.get('mean_min'))} | {fmt(c.get('median_min'))} "
            f"| {fmt(c.get('max_min'))} | {fmt(r.get('paired_diff_min'))} |")
        csv_rows.append([r["task_id"], st, b.get("n_eligible", 0),
                         b.get("mean_min"), b.get("median_min"),
                         b.get("max_min"), c.get("n_eligible", 0),
                         c.get("mean_min"), c.get("median_min"),
                         c.get("max_min"), r.get("paired_diff_min")])
    s = mc["summary"]
    ci = s["ci95"]
    ci_txt = (f"[{fmt(ci[0])}, {fmt(ci[1])}]" if ci else "not computable")
    lines.append(
        f"| **Primary statistic (12-task equal-weight mean)** | | | | | | "
        f"| | | | **{fmt(s['mean_diff_min'])} min, 95% CI {ci_txt} "
        f"(df = {s['df']})** |")
    text = "\n".join(lines) + "\n"
    notes = []
    for m in mc.get("noncomputable_tasks") or []:
        notes.append(f"- Not computable: {m['task_id']} — {m['reason']}")
    if notes:
        text += "\n" + "\n".join(notes) + "\n"
    return text, csv_rows


# ---------------------------------------------------------------- Table 3
TABLE3_ROWS = [
    ("state1_recovered", "State 1 — recovered"),
    ("state2_unrecovered", "State 2 — unrecovered"),
    ("state3_exec_failed", "State 3 — execution failed"),
    ("state3q_quota_within_state3", "— of which: state 3-Q (quota)"),
    ("state4_cancelled", "State 4 — cancelled"),
    ("state5_t2_unknown", "State 5 — T2 unknown"),
    ("measurement_missing_within_state5",
     "— of which: measurement missing"),
    ("state6_duplicate_events", "State 6 — duplicate events (count)"),
    ("interrupted_separate", "Interrupted (reported separately)"),
]


def table3(analysis):
    t3 = analysis["table3_population_by_arm"]
    arms = [a for a in ("B2B", "B2R", "B3") if a in t3]
    head = "| Classification | " + " | ".join(
        f"{a} n | {a} %" for a in arms) + " |"
    sep = "|---|" + "---|" * (2 * len(arms))
    lines = [head, sep]
    csv_rows = []
    for key, label in TABLE3_ROWS:
        cells, crow = [], [label]
        for a in arms:
            e = t3[a]
            n = e.get(key, 0)
            p = (e.get("proportions") or {}).get(key)
            cells += [str(n), fmt_pct(p)]
            crow += [n, p]
        lines.append(f"| {label} | " + " | ".join(cells) + " |")
        csv_rows.append(crow)
    cells, crow = [], ["Retrieved within τ (of all submitted)"]
    for a in arms:
        w = t3[a]["within_tau_of_all_submitted"]
        cells += [str(w["numerator"]), fmt_pct(w["rate"])]
        crow += [w["numerator"], w["rate"]]
    lines.append("| Retrieved within τ (of all submitted) | "
                 + " | ".join(cells) + " |")
    csv_rows.append(crow)
    sub = ", ".join(f"{a}: {t3[a]['submitted']}" for a in arms)
    lines.append(f"\nSubmitted denominator — {sub}. Proportions use the "
                 "full submitted denominator of each condition.")
    return "\n".join(lines) + "\n", csv_rows, arms


# ---------------------------------------------------------------- Table 4
def table4(analysis):
    rows = analysis["table4_execution_interval"]
    arms = [a for a in ("B2B", "B2R", "B3")
            if any(r.get(a) for r in rows)]
    head = "| Task | " + " | ".join(
        f"{a} n | {a} mean | {a} median" for a in arms) \
        + " | Diff of means (B3 − B2B) |"
    lines = [head, "|---|" + "---|" * (3 * len(arms) + 1)]
    csv_rows = []
    for r in rows:
        cells, crow = [], [r["task_id"]]
        for a in arms:
            v = r.get(a) or {}
            cells += [str(v.get("n", 0)), fmt(v.get("mean_min"), 2),
                      fmt(v.get("median_min"), 2)]
            crow += [v.get("n", 0), v.get("mean_min"),
                     v.get("median_min")]
        cells.append(fmt(r.get("diff_mean_min"), 2))
        crow.append(r.get("diff_mean_min"))
        lines.append(f"| {r['task_id']} | " + " | ".join(cells) + " |")
        csv_rows.append(crow)
    return "\n".join(lines) + "\n", csv_rows


# ---------------------------------------------------------------- Table 5
TABLE5_ROWS = [
    ("total_polls", "Total polls", None),
    ("failed_polls", "Failed polls", None),
    ("poll_failure_rate", "Poll failure rate", "pct"),
    ("polls_per_job_mean", "Polls per job (mean)", 2),
    ("jobs_with_poll_log", "Jobs with a poll log", None),
    ("cpu_sec_total", "Polling CPU, total (s)", 2),
    ("cpu_sec_per_job_mean", "Polling CPU per job (mean, s)", 3),
]


def table5(analysis):
    t5 = analysis.get("table5_operational_cost")
    if not t5:
        return ("Table 5 requires the poll log; analyze_v3 was run "
                "without --poll-log.\n"), [], []
    arms = [a for a in ("B2B", "B2R", "B3") if isinstance(t5.get(a), dict)]
    lines = ["| Indicator | " + " | ".join(arms) + " |",
             "|---|" + "---|" * len(arms)]
    csv_rows = []
    for key, label, kind in TABLE5_ROWS:
        cells, crow = [], [label]
        for a in arms:
            v = t5[a].get(key)
            if kind == "pct":
                cells.append(fmt_pct(v, 2))
            elif kind is None:
                cells.append("—" if v is None else str(v))
            else:
                cells.append(fmt(v, kind))
            crow.append(v)
        for a in ("B2B", "B2R", "B3"):
            if a not in arms:
                cells.append("—")
        lines.append(f"| {label} | " + " | ".join(cells) + " |")
        csv_rows.append(crow)
    lines.append("\nB3 performs no polling; its resident cost is recorded "
                 "separately under the run manifest's method and is not "
                 "part of the polling indicators above.")
    panel = t5.get("per_job_panel_B2B") or []
    return "\n".join(lines) + "\n", csv_rows, panel


# ---------------------------------------------------------------- Figure 1
def _pairwise_spread(a_vals, b_vals):
    """反復間の対応差の広がり: 全ペア差 (B3_i − B2B_j) の IQR と範囲."""
    if not a_vals or not b_vals:
        return None
    diffs = sorted(x - y for x in a_vals for y in b_vals)
    n = len(diffs)

    def q(p):
        i = min(n - 1, max(0, round(p * (n - 1))))
        return diffs[i]
    return {"q1": q(0.25), "q3": q(0.75), "min": diffs[0], "max": diffs[-1]}


def figure1(analysis, figdir, datadir):
    mc = analysis["main_comparison"]
    diffs = {d["task_id"]: d["diff_min"]
             for d in mc.get("per_task_diff") or []}
    missing = {m["task_id"]: m["reason"]
               for m in mc.get("noncomputable_tasks") or []}
    trials = analysis.get("figure2_trial_values") or {}
    by_task = {}
    for arm, pts in trials.items():
        for p in pts:
            by_task.setdefault(p["task_id"], {}).setdefault(
                arm, []).append(p["restricted_min"])
    tasks = [r["task_id"] for r in analysis["table2_per_task"]]
    fig, ax = plt.subplots(figsize=(7.4, 4.6))
    ylabels, csv_rows = [], []
    y = 0
    for t in reversed(tasks):
        y += 1
        ylabels.append(t)
        if t in missing:
            ax.text(0.02, y, "not computable — " + missing[t],
                    fontsize=7, color=GREY, va="center")
            csv_rows.append([t, None, None, None, None, None, missing[t]])
            continue
        d = diffs.get(t)
        sp = _pairwise_spread(by_task.get(t, {}).get("B3", []),
                              by_task.get(t, {}).get("B2B", []))
        if sp:
            ax.plot([sp["min"], sp["max"]], [y, y], color=LIGHT,
                    lw=3, solid_capstyle="butt", zorder=1)
            ax.plot([sp["q1"], sp["q3"]], [y, y], color=ACCENT,
                    lw=3, solid_capstyle="butt", zorder=2)
        if d is not None:
            ax.plot([d], [y], marker="o", ms=5, color="#1a1a1a",
                    zorder=3)
        csv_rows.append([t, d, sp["q1"] if sp else None,
                         sp["q3"] if sp else None,
                         sp["min"] if sp else None,
                         sp["max"] if sp else None, ""])
    s = mc["summary"]
    if s.get("ci95"):
        y0 = 0.15
        lo, hi, m = s["ci95"][0], s["ci95"][1], s["mean_diff_min"]
        diamond = Polygon([(lo, y0), (m, y0 + 0.28), (hi, y0),
                           (m, y0 - 0.28)], closed=True,
                          facecolor=ACCENT, edgecolor="#1a1a1a", lw=0.6)
        ax.add_patch(diamond)
        import matplotlib.transforms as mtransforms
        blend = mtransforms.blended_transform_factory(ax.transAxes,
                                                      ax.transData)
        ax.text(0.995, y0, "Primary statistic (mean, 95% CI)",
                transform=blend, ha="right", va="center", fontsize=7.5)
        ylabels.append("Primary statistic")
    ax.axvline(0, color="#1a1a1a", lw=0.8)
    ax.set_yticks(range(1, len(tasks) + 1))
    ax.set_yticklabels([t for t in tasks][::-1])
    ax.set_ylim(0, len(tasks) + 0.9)
    ax.set_xlabel("Within-task paired difference in restricted retrieval "
                  "time, B3 − B2B (min)")
    ax.set_title("Figure 1. Per-task paired differences with the primary "
                 "statistic (diamond: mean and 95% CI)")
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.grid(axis="x", color="#e3e3e3", lw=0.5)
    write_csv(os.path.join(datadir, "figure1-paired-diff.csv"),
              ["task_id", "mean_diff_min", "pairwise_q1", "pairwise_q3",
               "pairwise_min", "pairwise_max", "note"],
              list(reversed(csv_rows)))
    return save_fig(fig, figdir, "figure1-paired-diff")


# ---------------------------------------------------------------- Figure 2
def figure2(analysis, figdir, datadir):
    trials = analysis.get("figure2_trial_values") or {}
    arms = [a for a in ("B2B", "B2R", "B3") if trials.get(a)]
    fig, axes = plt.subplots(1, len(arms), figsize=(7.4, 3.4),
                             sharex=True, squeeze=False)
    csv_rows = []
    rng_state = 20261212
    for ax, arm in zip(axes[0], arms):
        pts = trials[arm]
        xs = [max(p["restricted_min"], 1e-4) for p in pts]
        # 決定的なジッタ（再現性のため乱数列を固定）
        jit = []
        s = rng_state
        for _ in xs:
            s = ([MASKED] * s + 12345) % (2 ** 31)
            jit.append(0.75 + 0.5 * (s / 2 ** 31))
        normal = [(x, j) for x, j, p in zip(xs, jit, pts)
                  if not p["capped_at_tau"]]
        capped = [(x, j) for x, j, p in zip(xs, jit, pts)
                  if p["capped_at_tau"]]
        if normal:
            ax.scatter([x for x, _ in normal], [j for _, j in normal],
                       s=14, color=ACCENT, alpha=0.75, lw=0)
        if capped:
            ax.scatter([x for x, _ in capped], [j for _, j in capped],
                       s=42, marker="x", color="#b03030", lw=1.1)
        ax.set_xscale("log")
        ax.axvline(TAU_MIN, color=GREY, lw=0.7, ls="--")
        ax.set_title(f"{arm} (n = {len(pts)})")
        ax.set_ylim(0.4, 1.6)
        ax.set_yticks([])
        for spine in ("top", "right", "left"):
            ax.spines[spine].set_visible(False)
        ax.grid(axis="x", color="#e3e3e3", lw=0.5)
        for p in pts:
            csv_rows.append([arm, p["job_id"], p["task_id"],
                             p["restricted_min"], p["capped_at_tau"]])
    fig.supxlabel(
        "Restricted retrieval time min(T3 − T2, τ) (min, log scale); "
        "× = reached τ", fontsize=8)
    fig.suptitle("Figure 2. Every eligible trial's restricted retrieval "
                 "time, by condition", fontsize=9)
    write_csv(os.path.join(datadir, "figure2-trial-values.csv"),
              ["arm", "job_id", "task_id", "restricted_min",
               "capped_at_tau"], csv_rows)
    return save_fig(fig, figdir, "figure2-distributions")


# ---------------------------------------------------------------- Figure 3
def _base_grid_sec(poll_entries):
    """照会ログから基礎グリッド間隔（scheduled の差分の最頻値）を推定."""
    by_job = {}
    for e in poll_entries:
        if e.get("scheduled") is not None:
            by_job.setdefault(e["job_id"], []).append(e["scheduled"])
    diffs = []
    for ts in by_job.values():
        ts = sorted(ts)
        diffs += [round(b - a, 3) for a, b in zip(ts, ts[1:]) if b > a]
    if not diffs:
        return None
    return statistics.mode([d for d in diffs if d > 0])


def _thinned_latencies(records, poll_entries, deltas):
    """感度ランの B2B ジョブの照会ログを間引き, 各 Δ' の検知遅延（秒）
    の中央値を出す. 導出は scheduled 基準（予行演習 所見7 の推奨）.

    前提（プロトコル §5.7）: 基礎ログは主ランと分離した感度ランの
    全照会ログ（検知後も観測上限まで照会を続けたもの）でなければ
    ならない. 主ランのログ（検知で打ち切り）を渡すと, 粗いグリッドに
    検知照会が乗ったジョブだけが残る選択バイアスが生じる. 呼び出し側
    は --thin-records / --thin-poll-log に感度ランのログだけを渡すこと.
    """
    rec = {r["job_id"]: r for r in records
           if r.get("arm") == "B2B" and r.get("t2") is not None}
    by_job = {}
    for e in poll_entries:
        if e["job_id"] in rec:
            by_job.setdefault(e["job_id"], []).append(e)
    out = {}
    for d in deltas:
        vals = []
        for jid, ents in by_job.items():
            ents = sorted(ents, key=lambda e: e["started"])
            first_sched = min(e.get("scheduled", e["started"])
                              for e in ents)
            r = rec[jid]
            phase = first_sched - r["t1"]
            mapped = [{**e, "started": e.get("scheduled", e["started"])}
                      for e in ents]
            t3 = derive_t3_from_poll_log(mapped, float(d), r["t1"],
                                         phase_offset_sec=phase)
            if t3 is not None:
                vals.append(t3 - r["t2"])
        if vals:
            out[d] = {"median_sec": statistics.median(vals),
                      "n_jobs": len(vals)}
    return out


def figure3(analysis, prelim, records, poll_entries, figdir, datadir):
    csv_rows = []
    # 実測点（予備評価）: 遅延中央値・失敗率・照会回数/ジョブ
    measured = {}
    for key, c in (prelim.get("candidates") or {}).items():
        d = float(key)
        measured[d] = {
            "latency_median_sec": c.get("delay_median"),
            "failure_rate": c.get("poll_error_rate"),
            "polls_per_job": c.get("polls_per_job_mean"),
            "source": "preliminary evaluation (measured)"}
        csv_rows.append([d, "measured-prelim",
                         c.get("delay_median"), c.get("delay_mean"),
                         c.get("poll_error_rate"),
                         c.get("polls_per_job_mean"),
                         c.get("cpu_per_job_mean"), c.get("delay_n")])
    # 実測点（本計測）: 30秒 = B2B, 900秒 = B2R
    trials = analysis.get("figure2_trial_values") or {}
    t5 = analysis.get("table5_operational_cost") or {}
    for arm, d in (("B2B", 30.0), ("B2R", 900.0)):
        pts = trials.get(arm) or []
        if pts:
            med = statistics.median(p["restricted_min"] for p in pts)
            e = t5.get(arm) or {}
            cur = measured.setdefault(d, {})
            cur.update({
                "latency_median_sec_main": med * 60.0,
                "failure_rate_main": e.get("poll_failure_rate"),
                "polls_per_job_main": e.get("polls_per_job_mean"),
                "source_main": "main run (measured)"})
            csv_rows.append([d, "measured-main", med * 60.0, None,
                             e.get("poll_failure_rate"),
                             e.get("polls_per_job_mean"),
                             e.get("cpu_sec_per_job_mean"), len(pts)])
    # 間引き導出（遅延のみ・推定）: 入力は感度ランの基礎ログ
    thinned = {}
    if records and poll_entries:
        base = _base_grid_sec(poll_entries)
        if base:
            cand = [d for d in (2, 5, 10, 30, 60, 120, 300, 600, 900)
                    if d > base
                    and abs(d / base - round(d / base)) < 1e-9]
            thinned = _thinned_latencies(records, poll_entries, cand)
            for d, v in thinned.items():
                csv_rows.append([d, "thinned-estimate",
                                 v["median_sec"], None, None, None,
                                 None, v["n_jobs"]])
    deltas = sorted(measured)
    fig, axes = plt.subplots(3, 1, figsize=(7.4, 5.6), sharex=True)
    # --- 遅延
    ax = axes[0]
    xs = [d for d in deltas if measured[d].get("latency_median_sec")]
    ax.plot(xs, [measured[d]["latency_median_sec"] for d in xs],
            marker="o", ms=5, color=ACCENT, lw=1.2,
            label="Measured (preliminary evaluation)")
    xm = [d for d in deltas
          if measured[d].get("latency_median_sec_main")]
    if xm:
        ax.plot(xm, [measured[d]["latency_median_sec_main"] for d in xm],
                marker="s", ms=6, mfc="none", color="#1a1a1a", lw=0,
                label="Measured (main run)")
    if thinned:
        xt = sorted(thinned)
        ax.plot(xt, [thinned[d]["median_sec"] for d in xt],
                marker="o", ms=6, mfc="none", color=GREY, lw=0,
                label="Thinned estimate (sensitivity-run base log)")
    grid = [1, 1000]
    ax.plot(grid, [g / 2 for g in grid], color=GREY, lw=0.7, ls="--",
            label="Ideal mean Δ/2")
    ax.plot(grid, grid, color=GREY, lw=0.7, ls=":",
            label="Ideal max Δ")
    ax.set_ylabel("Median detection\nlatency (s)")
    ax.set_yscale("log")
    ax.legend(loc="upper left", frameon=False)
    # --- 失敗率
    ax = axes[1]
    xs = [d for d in deltas if measured[d].get("failure_rate") is not None]
    ax.plot(xs, [100 * measured[d]["failure_rate"] for d in xs],
            marker="o", ms=5, color=ACCENT, lw=1.2)
    xm = [d for d in deltas
          if measured[d].get("failure_rate_main") is not None]
    if xm:
        ax.plot(xm, [100 * measured[d]["failure_rate_main"] for d in xm],
                marker="s", ms=6, mfc="none", color="#1a1a1a", lw=0)
    ax.set_ylabel("Poll failure\nrate (%)")
    # --- 負荷
    ax = axes[2]
    xs = [d for d in deltas if measured[d].get("polls_per_job")]
    ax.plot(xs, [measured[d]["polls_per_job"] for d in xs],
            marker="o", ms=5, color=ACCENT, lw=1.2)
    # Δ=60秒の負荷点は usage_limited 終端が過半を占めるブロックで測定され
    # 他の点と直接比較できないため, 視覚的に分離する (AG 事実確認 MAJ-2(3)
    # の変更仕様. K-1 の図再生成要件として実施).
    if measured.get(60.0, {}).get("polls_per_job"):
        ax.plot([60.0], [measured[60.0]["polls_per_job"]],
                marker="D", ms=7, mfc="none", mec="#b03030", mew=1.3,
                lw=0)
    xm = [d for d in deltas if measured[d].get("polls_per_job_main")]
    if xm:
        ax.plot(xm, [measured[d]["polls_per_job_main"] for d in xm],
                marker="s", ms=6, mfc="none", color="#1a1a1a", lw=0)
    ax.set_ylabel("Polls per job\n(mean)")
    ax.set_yscale("log")
    ax.set_xlabel("Polling interval Δ (s, log scale)")
    for ax in axes:
        ax.set_xscale("log")
        ax.axvline(30, color=LIGHT, lw=1.2, zorder=0)
        ax.grid(color="#e3e3e3", lw=0.5)
        for spine in ("top", "right"):
            ax.spines[spine].set_visible(False)
    axes[0].set_title("Figure 4. Sensitivity to the polling interval "
                      "(vertical line: Δ_main = 30 s; 900 s = reference "
                      "condition B2R)")
    write_csv(os.path.join(datadir, "figure3-sensitivity.csv"),
              ["delta_sec", "kind", "latency_median_sec",
               "latency_mean_sec", "poll_failure_rate", "polls_per_job",
               "cpu_sec_per_job", "n"], csv_rows)
    return save_fig(fig, figdir, "figure3-sensitivity")


# ---------------------------------------------------------------- Figure 4
def figure4(staged, figdir, datadir):
    jobs = staged.get("jobs") or []
    conds = []
    for j in jobs:
        if j["condition"] not in conds:
            conds.append(j["condition"])
    fig, ax = plt.subplots(figsize=(7.4, 1.5 + 0.85 * len(conds)))
    csv_rows = []
    ylabels = []
    for i, cond in enumerate(conds):
        y = len(conds) - i
        ylabels.append(cond)
        js = [j for j in jobs if j["condition"] == cond]

        def med(key_from, key_to):
            vals = [j[key_to] - j[key_from] for j in js
                    if j.get(key_from) is not None
                    and j.get(key_to) is not None]
            return statistics.median(vals) if vals else None
        b1 = med("t2", "t3")
        b2 = med("t2", "t4a")
        b3 = med("t2", "t4b")
        ext = max((j["t4b"] - j["t2"] for j in js
                   if j.get("t4b") is not None), default=None)
        x0 = 0.5
        segs = []
        if b1 is not None:
            segs.append((x0, b1, ACCENT, None, "T2→T3"))
            x0 = b1
        if b2 is not None and b1 is not None:
            segs.append((b1, b2, LIGHT, None, "T3→T4a"))
            x0 = b2
        if b3 is not None and b2 is not None:
            segs.append((b2, b3, "#e8e2d4", "///", "T4a→T4b (conversation)"))
        for lo, hi, color, hatch, _lab in segs:
            ax.barh(y, max(hi - lo, hi * 0.02), left=max(lo, 0.5),
                    height=0.45, color=color, hatch=hatch,
                    edgecolor="#444444", lw=0.4)
        if ext is not None:
            ax.plot([ext], [y], marker="|", ms=14, color="#b03030",
                    mew=1.4)
        csv_rows.append([cond, len(js), b1, b2, b3, ext])
    ax.set_yticks(range(len(conds), 0, -1))
    ax.set_yticklabels(ylabels)
    ax.set_xscale("log")
    ax.set_xlabel("Seconds since T2 (log scale)\nSegments: T2→T3, "
                  "T3→T4a (control layer); hatched: T4a→T4b "
                  "(conversation layer); red tick = maximum extent")
    ax.set_title("Figure 4. Staged latency by condition (median stage "
                 "boundaries)")
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.grid(axis="x", color="#e3e3e3", lw=0.5)
    write_csv(os.path.join(datadir, "figure4-staged.csv"),
              ["condition", "n_jobs", "median_t3_minus_t2_sec",
               "median_t4a_minus_t2_sec", "median_t4b_minus_t2_sec",
               "max_t4b_minus_t2_sec"], csv_rows)
    return save_fig(fig, figdir, "figure4-staged")


# ---------------------------------------------------------------- Figure 5
def figure5(baseline, figdir, datadir):
    jobs = baseline.get("jobs") or []
    vals = [(j.get("job_id", ""), j.get("recovery_t2_t3_min"))
            for j in jobs]
    vals = [(jid, v) for jid, v in vals if v is not None]
    vals.sort(key=lambda kv: kv[1])
    summ = (baseline.get("summary") or {}).get("recovery_t2_t3_min") or {}
    med, mx = summ.get("median"), summ.get("max")
    fig, ax = plt.subplots(figsize=(7.4, 3.2))
    ys = list(range(1, len(vals) + 1))
    ax.scatter([v for _, v in vals], ys, s=34, color=ACCENT, zorder=3)
    labels = []
    csv_rows = []
    for i, (jid, v) in enumerate(vals):
        labels.append(jid[:8])
        csv_rows.append([i + 1, jid, v])
    if med is not None:
        ax.axvline(med, color="#1a1a1a", lw=0.9, ls="--")
        ax.text(med, len(vals) + 0.62, f"median {med:.2f}",
                ha="center", fontsize=7.5)
    if mx is not None:
        ax.axvline(mx, color="#b03030", lw=0.9, ls=":")
        ax.text(mx, len(vals) + 0.62, f"max {mx:.2f}",
                ha="center", fontsize=7.5, color="#b03030")
    ax.set_ylim(0.3, len(vals) + 1.15)
    ax.set_yticks(ys)
    ax.set_yticklabels(labels)
    ax.set_ylabel("Baseline job (id, first 8 chars)")
    ax.set_xlabel("T2→T3 retrieval delay (min)")
    ax.set_title("Figure 5. Frozen pre-redesign baseline: all nine jobs' "
                 "T2→T3 values", pad=15)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.grid(axis="x", color="#e3e3e3", lw=0.5)
    write_csv(os.path.join(datadir, "figure5-baseline.csv"),
              ["rank", "job_id", "t2_t3_min"], csv_rows)
    return save_fig(fig, figdir, "figure5-baseline")


# ------------------------------------------------------- results summary
def _fmt_ci(ci):
    if not ci:
        return "not computable"
    return f"[{ci[0]:.3f}, {ci[1]:.3f}]"


def results_summary(analysis):
    mc = analysis["main_comparison"]
    p = mc.get("presentation") or {}
    s = mc["summary"]
    sens = analysis.get("sensitivity_bounds") or {}
    lines = ["# Results summary (generated from the main-analysis output)",
             "",
             "## Primary comparison (B3 − B2B, restricted retrieval time)",
             "",
             f"- Primary estimand (12-task equal-weight mean paired "
             f"difference): {fmt(s['mean_diff_min'])} min",
             f"- 95% CI: {_fmt_ci(s['ci95'])} (df = {s['df']}, "
             f"n tasks = {s.get('n_tasks', s.get('n'))})",
             f"- Interval status: {p.get('interval_status')}; "
             f"includes zero: {p.get('ci_includes_zero')}; "
             f"worsening noted: {p.get('worsening_noted')}"]
    dr = p.get("delta_reference") or {}
    if dr:
        lines.append(f"- Position vs −δ (δ = {dr.get('delta_min')} min, "
                     f"descriptive reference only): "
                     f"{dr.get('ci_position_vs_minus_delta')}")
    lines += ["",
              "## Sensitivity bounds (§7.4)",
              "",
              f"- Estimand range under extreme placements: "
              f"{_fmt_ci(sens.get('estimand_range_min'))} min "
              f"(tasks used: {sens.get('n_tasks_used')}, "
              f"affected jobs: {sens.get('n_affected_jobs')})",
              f"- At lower extreme: {_fmt_ci((sens.get('at_lower_extreme') or {}).get('ci95'))}; "
              f"at upper extreme: {_fmt_ci((sens.get('at_upper_extreme') or {}).get('ci95'))}",
              f"- Sign / zero-inclusion stable: "
              f"{sens.get('sign_or_zero_stable')}",
              "",
              "## Achievement rate at 5 min (secondary, descriptive)",
              ""]
    for arm, a in (analysis.get("achievement_secondary") or {}).items():
        lines.append(f"- {arm}: {a['numerator']}/{a['denominator']} "
                     f"= {fmt_pct(a['rate'], 1)} "
                     f"(cluster-bootstrap 95% CI: "
                     f"{_fmt_ci(a.get('cluster_bootstrap_ci95'))}; "
                     f"indeterminate: {a['indeterminate']}; "
                     f"data errors excluded: "
                     f"{a['data_errors_excluded']})")
        if a.get("ci_note"):
            lines.append(f"  - Note: {a['ci_note']}")
    ra = p.get("reported_alongside") or {}
    if ra:
        def _round(x):
            if isinstance(x, float):
                return round(x, 4)
            if isinstance(x, dict):
                return {k: _round(v) for k, v in x.items()}
            if isinstance(x, list):
                return [_round(v) for v in x]
            return x
        lines += ["", "## Reported alongside (§5.6)", ""]
        for k, v in ra.items():
            lines.append(f"- {k}: {_round(v)}")
    de = analysis.get("data_errors") or []
    lines += ["", f"## Data errors flagged: {len(de)}", ""]
    for e in de:
        lines.append(f"- {e}")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(
        description="実験B ポストラン図表生成 (原稿 §5)")
    ap.add_argument("--analysis", required=True)
    ap.add_argument("--records")
    ap.add_argument("--poll-log")
    ap.add_argument("--thin-records",
                    help="感度ランの records (間引き導出用, 主ランと分離)")
    ap.add_argument("--thin-poll-log",
                    help="感度ランの poll log (検知後も続けた全照会ログ)")
    ap.add_argument("--prelim-summary")
    ap.add_argument("--baseline")
    ap.add_argument("--registry")
    ap.add_argument("--staged")
    ap.add_argument("--outdir", required=True)
    args = ap.parse_args(argv)

    tabdir = os.path.join(args.outdir, "tables")
    figdir = os.path.join(args.outdir, "figures")
    datadir = os.path.join(args.outdir, "data")
    for d in (tabdir, figdir, datadir):
        os.makedirs(d, exist_ok=True)

    analysis = load_json(args.analysis)
    manifest = {"inputs": {}, "outputs": {}, "skipped": []}
    for name, path in (("analysis", args.analysis),
                       ("records", args.records),
                       ("poll_log", args.poll_log),
                       ("thin_records", args.thin_records),
                       ("thin_poll_log", args.thin_poll_log),
                       ("prelim_summary", args.prelim_summary),
                       ("baseline", args.baseline),
                       ("registry", args.registry),
                       ("staged", args.staged)):
        if path:
            manifest["inputs"][name] = {
                "path": path,
                "sha256": sha256_of(path) if os.path.exists(path)
                else None}

    strata = {}
    if args.registry and os.path.exists(args.registry):
        reg = load_json(args.registry)
        for t in reg.get("tasks") or []:
            layer = t.get("layer") or ""
            strata[t["task_id"]] = layer.split("（")[0].strip()

    # --- tables
    t2_text, t2_csv = table2(analysis, strata)
    t3_text, t3_csv, _arms = table3(analysis)
    t4_text, t4_csv = table4(analysis)
    t5_text, t5_csv, panel = table5(analysis)
    for name, text, header, rows in (
            ("table2", t2_text,
             ["task_id", "stratum", "B2B_n", "B2B_mean_min",
              "B2B_median_min", "B2B_max_min", "B3_n", "B3_mean_min",
              "B3_median_min", "B3_max_min", "paired_diff_min"], t2_csv),
            ("table3", t3_text,
             ["classification", "B2B_n", "B2B_prop", "B2R_n", "B2R_prop",
              "B3_n", "B3_prop"], t3_csv),
            ("table4", t4_text,
             ["task_id", "B2B_n", "B2B_mean_min", "B2B_median_min",
              "B2R_n", "B2R_mean_min", "B2R_median_min", "B3_n",
              "B3_mean_min", "B3_median_min", "diff_mean_min"], t4_csv),
            ("table5", t5_text,
             ["indicator", "B2B", "B2R", "B3"], t5_csv)):
        with open(os.path.join(tabdir, f"{name}.md"), "w",
                  encoding="utf-8") as fh:
            fh.write(text)
        write_csv(os.path.join(tabdir, f"{name}.csv"), header, rows)
        manifest["outputs"][name] = f"tables/{name}.md (+ .csv)"
    if panel:
        write_csv(os.path.join(tabdir, "table5-panel-b2b.csv"),
                  ["job_id", "task_id", "poll_count", "restricted_min"],
                  [[p["job_id"], p["task_id"], p["poll_count"],
                    p["restricted_min"]] for p in panel])
        manifest["outputs"]["table5_panel"] = \
            "tables/table5-panel-b2b.csv"
    with open(os.path.join(tabdir, "tables-all.md"), "w",
              encoding="utf-8") as fh:
        fh.write("## Table 2\n\n" + t2_text + "\n## Table 3\n\n" + t3_text
                 + "\n## Table 4\n\n" + t4_text + "\n## Table 5\n\n"
                 + t5_text)
    with open(os.path.join(args.outdir, "results-summary.md"), "w",
              encoding="utf-8") as fh:
        fh.write(results_summary(analysis))
    manifest["outputs"]["results_summary"] = "results-summary.md"

    # --- figures
    manifest["outputs"]["figure1"] = figure1(analysis, figdir, datadir)
    manifest["outputs"]["figure2"] = figure2(analysis, figdir, datadir)
    if args.prelim_summary and os.path.exists(args.prelim_summary):
        prelim = load_json(args.prelim_summary)
        thin_records = (load_jsonl(args.thin_records)
                        if args.thin_records else [])
        thin_polls = (load_jsonl(args.thin_poll_log)
                      if args.thin_poll_log else [])
        manifest["outputs"]["figure3"] = figure3(
            analysis, prelim, thin_records, thin_polls, figdir, datadir)
        if not thin_polls:
            manifest["skipped"].append(
                {"item": "figure3-thinned-points",
                 "reason": "sensitivity-run base log not provided "
                 "(protocol §5.7: thinning derives from the separate "
                 "sensitivity run's full poll log, never from the main "
                 "run's detection-truncated log); Figure 3 generated "
                 "with measured points only"})
    else:
        manifest["skipped"].append(
            {"item": "figure3", "reason": "preliminary-evaluation "
             "summary.json not provided"})
    if args.staged and os.path.exists(args.staged):
        manifest["outputs"]["figure4"] = figure4(
            load_json(args.staged), figdir, datadir)
    else:
        reason = ("staged-latency extraction (T4a/T4b) not provided; "
                  "Figure 4 requires the separate extraction described "
                  "in the runbook and is not part of the analyze_v3 "
                  "output")
        with open(os.path.join(figdir, "figure4-staged.SKIPPED.txt"),
                  "w", encoding="utf-8") as fh:
            fh.write(reason + "\n")
        manifest["skipped"].append({"item": "figure4", "reason": reason})
    if args.baseline and os.path.exists(args.baseline):
        manifest["outputs"]["figure5"] = figure5(
            load_json(args.baseline), figdir, datadir)
    else:
        manifest["skipped"].append(
            {"item": "figure5", "reason": "frozen-baseline JSON not "
             "provided"})

    with open(os.path.join(args.outdir, "assets-manifest.json"), "w",
              encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"outputs": sorted(manifest["outputs"]),
                      "skipped": manifest["skipped"]},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

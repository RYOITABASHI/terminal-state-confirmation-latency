#!/usr/bin/env python3
"""実験C Figure 6（原稿表示 Figure 7）の生成 — 固定スクリプト.

入力はポストランの採点出力のみ:
  [MASKED]
各セルの観測上限 M8 は凍結正本
  protocol/experiment-c-preregistration-FREEZE-READY-20261212.md §2
の登録値（秒）をそのまま転記した定数であり, ここで再計算しない.

図の符号化:
  - 回復した試行のうち M3（回復所要時間）を持つもの: M3 の位置に ●
  - 回復失敗の試行: 観測上限 M8 の位置に ×（回復時刻は存在しないため,
    上限位置に打ち切りとして置く. キャプションに明記）
  - C-F4-i / C-F4-ii は設計上 M3 を置かないセルであり, 時間軸上の点は
    描かない. 成否は行ラベル（recovered n/5）と Table 6 が担う
  - 期限後回収・未実施の試行は本ランに存在しない（いずれも 0 件）

出力:
  assets/figures/figure6-exp-c-recovery.{svg,pdf,png}
  assets/data/figure6-exp-c-recovery.csv（図の元データ）
  標準出力に生成マニフェスト（入力 SHA-256 等）を JSON で出す
"""
import csv
import hashlib
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCORES = os.path.join(REPO, "[MASKED]")
FIGDIR = os.path.join(REPO, "assets/figures")
DATADIR = os.path.join(REPO, "assets/data")

# 凍結正本 §2 の登録 M8（秒）. C-F4-i/ii は有限窓 600 秒.
M8 = {
    "C-F1-a": 720, "C-F1-b": 720, "C-F2": 600, "C-F3": 720,
    "C-F4-i": 600, "C-F4-ii": 600, "C-F14": 480, "C-F16": 720,
    "C-F5": 900, "C-F6": 360, "C-F7-short": 360, "C-F7-long": 900,
    "C-F8": 360, "C-F9": 360, "C-F12": 1440, "C-F15": 1800,
    "C-F10": 360, "C-F11-i": 360, "C-F11-ii": 360,
}
GROUPS = [
    ("Group 1 — process faults", ["C-F1-a", "C-F1-b", "C-F2", "C-F3",
                                  "C-F4-i", "C-F4-ii", "C-F14", "C-F16"]),
    ("Group 2 — notification, delivery and path faults",
     ["C-F5", "C-F6", "C-F7-short", "C-F7-long", "C-F8", "C-F9",
      "C-F12", "C-F15"]),
    ("Group 3 — non-success terminal states", ["C-F10", "C-F11-i", "C-F11-ii"]),
]
NO_M3_CELLS = {"C-F4-i", "C-F4-ii"}  # 設計上 M3 を置かない

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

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
ACCENT = "#46637f"
GREY = "#8a8a8a"
RED = "#b03030"


def sha256_of(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def main():
    rows = []
    with open(SCORES, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    # 実施された 95 fault 試行のみ（部分レコード＝分類なし行は分母外）
    trials = [r for r in rows
              if r.get("kind") == "fault" and r.get("ledger_classification")]
    assert len(trials) == 95, len(trials)

    cells = [c for _, cs in GROUPS for c in cs]
    by_cell = {c: [] for c in cells}
    for r in trials:
        by_cell[r["cell_id"]].append(r)

    os.makedirs(FIGDIR, exist_ok=True)
    os.makedirs(DATADIR, exist_ok=True)
    csv_path = os.path.join(DATADIR, "figure6-exp-c-recovery.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["trial_id", "cell_id", "group", "classification",
                    "M3_sec", "M8_sec"])
        for gi, (_, cs) in enumerate(GROUPS, start=1):
            for c in cs:
                for r in sorted(by_cell[c], key=lambda x: x["trial_id"]):
                    w.writerow([r["trial_id"], c, gi,
                                r["ledger_classification"],
                                "" if r["M3_sec"] is None else
                                f"{r['M3_sec']:.4f}", M8[c]])

    # y 位置: 群の間に 1.1 行分の間隔を空け, 群名をその間隔に置く
    y = {}
    group_label_y = {}
    yy = 0.0
    for gi, (gname, cs) in enumerate(GROUPS):
        if gi > 0:
            yy += 1.1
            group_label_y[gname] = yy - 0.55
        for c in cs:
            y[c] = yy
            yy += 1.0
    y_top = yy - 1.0
    # matplotlib は y 上向き: 先頭の群を上に置くため反転する
    for c in y:
        y[c] = y_top - y[c]
    group_label_y = {g: y_top - v + 1.0 for g, v in group_label_y.items()}

    fig, ax = plt.subplots(figsize=(7.2, 0.34 * (y_top + 2.2)))
    legend_done = set()
    for c in cells:
        cap = M8[c]
        ax.plot([cap, cap], [y[c] - 0.32, y[c] + 0.32],
                color=GREY, lw=0.9, zorder=1)
        rec = [r for r in by_cell[c]
               if r["ledger_classification"] == "recovered"]
        fail = [r for r in by_cell[c]
                if r["ledger_classification"] == "recovery_failed"]
        if c not in NO_M3_CELLS:
            xs = [r["M3_sec"] for r in rec]
            lab = None
            if "rec" not in legend_done:
                lab = "recovered (at M3)"
                legend_done.add("rec")
            ax.scatter(xs, [y[c]] * len(xs), s=26, color=ACCENT,
                       zorder=3, label=lab)
        else:
            ax.text(0.09, y[c], "no recovery-time measure by design",
                    va="center", ha="left", fontsize=7, color=GREY)
        if fail:
            lab = None
            if "fail" not in legend_done:
                lab = "recovery failed (at cap M8)"
                legend_done.add("fail")
            ax.scatter([cap] * len(fail),
                       [y[c] + (i - (len(fail) - 1) / 2) * 0.13
                        for i in range(len(fail))],
                       marker="x", s=34, color=RED, zorder=3, label=lab)
        ax.text(2650, y[c], f"{len(rec)}/5", va="center", ha="left",
                fontsize=7.5, color="#1a1a1a")
    ax.text(2650, y_top + 0.75, "recovered", va="center", ha="left",
            fontsize=7, color=GREY)
    for gname, ly in group_label_y.items():
        ax.text(0.09, ly, gname, va="center", ha="left",
                fontsize=7.5, color=GREY)
    ax.text(0.09, y_top + 0.75, GROUPS[0][0], va="center", ha="left",
            fontsize=7.5, color=GREY)

    ax.set_yticks([y[c] for c in cells])
    ax.set_yticklabels(cells)
    ax.set_xscale("log")
    ax.set_xlim(0.08, 2400)
    ax.set_ylim(-0.6, y_top + 1.05)
    ax.set_xlabel("Recovery time M3 (s, log scale); grey tick = observation "
                  "cap M8 per cell")
    ax.set_title("Experiment C: per-trial recovery times and observation "
                 "caps, by cell", fontsize=9)
    ax.legend(loc="upper left", frameon=False,
              bbox_to_anchor=(0.005, 0.995))
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(left=False)
    ax.grid(axis="x", color="#e3e3e3", lw=0.5, zorder=0)

    paths = {}
    for ext in ("svg", "pdf", "png"):
        p = os.path.join(FIGDIR, f"figure6-exp-c-recovery.{ext}")
        fig.savefig(p, dpi=200 if ext == "png" else None,
                    bbox_inches="tight")
        paths[ext] = p
    plt.close(fig)
    print(json.dumps({
        "input": SCORES,
        "input_sha256": sha256_of(SCORES),
        "trials_plotted": len(trials),
        "outputs": paths,
        "data_csv": csv_path,
    }, indent=2))


if __name__ == "__main__":
    sys.exit(main())

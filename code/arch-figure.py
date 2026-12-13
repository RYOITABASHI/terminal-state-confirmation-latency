#!/usr/bin/env python3
"""Architecture figure for the Agent Controller paper (Section 3.2) — v2.

Visual brush-up of arch-figure.py: same content, same components, same
edge semantics, same label wording (verbatim). Changes are purely
typographic / layout: consistent type hierarchy, aligned grid, wider and
better separated right-hand corridor lanes, cluster titles masked so
lines pass cleanly behind them, tighter vertical rhythm.

Code-drawn with matplotlib (vector SVG/PDF output, deterministic layout).
Content is grounded exclusively in manuscript Sections 3.2-3.7 and
arch-figure-input-content.md.

Regenerate:  python3 arch-figure-v2.py
Outputs:     arch-figure-v2.svg, arch-figure-v2.pdf (same directory)
"""
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

# ---------------------------------------------------------------- style
INK = "#20242a"
EDGE = "#454b52"
CLUSTER_FACE = "#f5f6f7"
CLUSTER_EDGE = "#aeb6bc"
BOX_FACE = "#ffffff"
STORE_FACE = "#e7eef5"      # single muted accent, centre only
STORE_EDGE = "#7e97ad"
PANEL_FACE = "#fbfcfd"
DASH = (0, (4, 2.4))

for cand in ("Liberation Sans", "DejaVu Sans"):
    if any(f.name == cand for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = cand
        break

FIG_W, FIG_H = 8.2, 7.9     # inches; coordinate space 104 x 104.5
XMAX, YMIN, YMAX = 104.0, -4.5, 100.0
TITLE = 9.3                 # box titles
BODY = 7.0                  # box body
SMALL = 6.4                 # edge labels
CLUSTER_T = 9.0

fig = plt.figure(figsize=(FIG_W, FIG_H), dpi=300)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, XMAX)
ax.set_ylim(YMIN, YMAX)
ax.axis("off")
RENDERER = fig.canvas.get_renderer()


def wrap(text, width):
    return "\n".join(textwrap.fill(p, width) for p in text.split("\n"))


def data_width(text_obj):
    px = text_obj.get_window_extent(RENDERER).width
    return px * XMAX / (FIG_W * fig.dpi)


LABEL_BBOX = dict(boxstyle="round,pad=0.16", fc="white", ec="none",
                  alpha=0.92)


def cluster(x, y, w, h, label):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0,rounding_size=1.1",
        linewidth=0.8, edgecolor=CLUSTER_EDGE, facecolor=CLUSTER_FACE,
        zorder=0))
    # title carries a cluster-fill mask so lines pass cleanly behind it
    ax.text(x + 2.5, y + h - 1.9, label, fontsize=CLUSTER_T,
            fontweight="bold", color=INK, va="center", ha="left", zorder=6,
            bbox=dict(boxstyle="round,pad=0.22", fc=CLUSTER_FACE,
                      ec="none"))


def box(x, y, w, h, title, body="", face=BOX_FACE, edge=EDGE,
        title_size=TITLE, body_size=BODY, style="-", lw=1.0, wrap_w=None,
        line_spacing=1.78):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0,rounding_size=0.9",
        linewidth=lw, edgecolor=edge, facecolor=face, linestyle=style,
        zorder=3))
    if body:
        ax.text(x + w / 2, y + h - 2.0, title, fontsize=title_size,
                fontweight="bold", color=INK, va="center", ha="center",
                zorder=4)
        ax.text(x + w / 2, y + h - 3.4, wrap(body, wrap_w),
                fontsize=body_size, color=INK, va="top", ha="center",
                zorder=4, linespacing=line_spacing / (body_size / 7.0))
    else:
        ax.text(x + w / 2, y + h / 2, title, fontsize=title_size,
                fontweight="bold", color=INK, va="center", ha="center",
                zorder=4)


def route(points, label=None, label_xy=None, dashed=False, color=EDGE,
          fs=SMALL, both=False, lw=1.0, label_rot=0):
    ls = DASH if dashed else "-"
    for (x1, y1), (x2, y2) in zip(points[:-2], points[1:-1]):
        ax.plot([x1, x2], [y1, y2], color=color, lw=lw, linestyle=ls,
                zorder=2, solid_capstyle="round")
    (x1, y1), (x2, y2) = points[-2], points[-1]
    ax.add_patch(FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle="<|-|>" if both else "-|>", mutation_scale=9,
        linewidth=lw, linestyle=ls, color=color, zorder=2,
        shrinkA=0, shrinkB=0))
    if label and label_xy:
        ax.text(label_xy[0], label_xy[1], label, fontsize=fs, color=INK,
                ha="center", va="center", zorder=5, rotation=label_rot,
                bbox=LABEL_BBOX)


# ---------------------------------------------------------------- clusters
cluster(2, 85, 100, 14, "Instructing side")
cluster(2, 31, 80, 49, "Agent Controller — resident control layer")
cluster(2, 1, 80, 28, "Execution hosts")

# ---------------------------------------------------------------- instructing side
box(5, 86.5, 41, 9, "Muse",
    "instructing side — instruction, dialogue, task management; "
    "submits and monitors jobs; returns ACK only after persistent storage",
    wrap_w=60)
box(58, 86.5, 43, 9, "Human", "retains final decision authority",
    wrap_w=60)

# ---------------------------------------------------------------- control layer, row 1
box(5, 63, 21, 13.5, "Dispatcher/Runner",
    "submits jobs; manages execution", wrap_w=29)
box(29, 63, 25, 13.5, "Job Store",
    "SQLite, WAL mode — single source of truth. All state is written "
    "to the database before any external action is taken (write-ahead).",
    face=STORE_FACE, edge=STORE_EDGE, wrap_w=36)
box(59, 63, 20, 13.5, "Approval Broker",
    "records approval requests; holds the job in the independent "
    "state awaiting_approval; relays the human's decision",
    title_size=8.8, body_size=6.6, wrap_w=29, line_spacing=1.69)

# three-state-axes panel (the job record)
PANEL_X, PANEL_Y, PANEL_W, PANEL_H = 5, 48, 49, 13.5
ax.add_patch(FancyBboxPatch(
    (PANEL_X, PANEL_Y), PANEL_W, PANEL_H,
    boxstyle="round,pad=0,rounding_size=0.9",
    linewidth=1.0, edgecolor=EDGE, facecolor=PANEL_FACE, zorder=3))
ax.text(PANEL_X + PANEL_W / 2, PANEL_Y + PANEL_H - 2.2,
        "The job record — three states on independent axes",
        fontsize=8.6, fontweight="bold", color=INK, va="center",
        ha="center", zorder=4)
ax.plot([PANEL_X + 3, PANEL_X + PANEL_W - 3],
        [PANEL_Y + PANEL_H - 3.7, PANEL_Y + PANEL_H - 3.7],
        color=STORE_EDGE, lw=0.7, zorder=4)

PANEL_FS = 6.3
PANEL_X0 = PANEL_X + 3.5
PANEL_LINES = [
    ("execution state: ",
     "queued … running … completed / failed — distinct states:", 0.0),
    ("", "awaiting_approval, usage_limited, orphaned", None),
    ("delivery state: ", "undelivered / delivered", 0.0),
    ("acknowledgement state: ", "unacknowledged / acknowledged", 0.0),
    ("normal sequence: ",
     "dispatched → running → completed → delivered → acknowledged", 0.0),
]
_line_y = PANEL_Y + PANEL_H - 5.4
_indent = 0.0
for lead, rest, indent in PANEL_LINES:
    if indent is None:
        indent = _indent
    x = PANEL_X0 + indent
    if lead:
        t = ax.text(x, _line_y, lead, fontsize=PANEL_FS, fontweight="bold",
                    color=INK, va="center", ha="left", zorder=4)
        w = data_width(t)
        if lead.startswith("execution"):
            _indent = w
        ax.text(x + w, _line_y, rest, fontsize=PANEL_FS, color=INK,
                va="center", ha="left", zorder=4)
    else:
        ax.text(x, _line_y, rest, fontsize=PANEL_FS, color=INK,
                va="center", ha="left", zorder=4)
    _line_y -= 1.8

box(59, 43.5, 20, 18, "Delivery Loop",
    "delivers results; redelivers unacknowledged results with "
    "backoff, no cap until ACK.\n"
    "Idempotent under the key (job_id, seq, result_digest); "
    "a digest mismatch returns a NACK.",
    title_size=8.8, body_size=6.7, wrap_w=31, line_spacing=1.71)

box(5, 32.5, 49, 14, "Reconciler",
    "state reconciliation at every startup: routes unacknowledged "
    "completed results to redelivery; verifies executor liveness; "
    "imports results of jobs that finished while the controller was "
    "down. A job whose execution outcome is unknown is never "
    "re-executed unconditionally; it is raised to the human side "
    "as “unknown”.",
    title_size=8.8, body_size=6.9, wrap_w=76, line_spacing=1.74)
ax.text(52, -2.6,
        "The control layer never approves on its own; pre-existing "
        "safety designs (approval gates, STOP-ALL) are not weakened.",
        fontsize=6.8, style="italic", color=INK, ha="center", va="center")

# ---------------------------------------------------------------- cron safety net
box(87, 33, 15, 18, "cron",
    "pre-existing periodic safety net — read-only: verifies the "
    "control layer's liveness; reports jobs that remain "
    "unacknowledged; no longer retrieves results",
    style=DASH, title_size=8.8, body_size=6.6, wrap_w=23,
    line_spacing=1.69)

# ---------------------------------------------------------------- execution hosts
ax.text(4.5, 12.2,
        wrap("A control program runs on each execution host.", 30),
        fontsize=BODY, color=INK, va="top", ha="left", linespacing=1.45)
box(32, 8, 28, 12, "Adapter",
    "one per agent — connection, event interpretation, "
    "translation of approval vocabularies, session resumption",
    title_size=8.8, body_size=6.8, wrap_w=42, line_spacing=1.74)
box(32, 2.5, 8.5, 4.5, "Codex", "", title_size=8.0)
box(41.5, 2.5, 10, 4.5, "Claude Code", "", title_size=8.0)
box(52.5, 2.5, 7.5, 4.5, "local LLM", "", title_size=8.0)

# ---------------------------------------------------------------- edges
# Muse -> Dispatcher/Runner : submit / monitor
route([(16, 86.5), (16, 76.7)], label="submit /\nmonitor jobs",
      label_xy=(9.8, 81.5))
# Dispatcher <-> Job Store : write-ahead state
route([(26, 70), (28.8, 70)], label="write-ahead state",
      label_xy=(27.4, 70), both=True, label_rot=90, fs=6.2)
# Job Store <-> Approval Broker : record request
route([(54, 72), (58.8, 72)], label="record request",
      label_xy=(56.4, 72), both=True, label_rot=90, fs=6.2)
# Job Store -> axes panel : job record
route([(42, 63), (42, 61.7)], label="job record",
      label_xy=(47.2, 62.3), fs=6.2)
# Approval Broker <-> Human : request / decision
route([(69.5, 76.5), (69.5, 86.3)], label="approval request /\nhuman decision",
      label_xy=(77.5, 81.5), both=True)
# Dispatcher -> Adapter : dispatch (left inside lane)
route([(5, 68), (3.2, 68), (3.2, 14), (31.8, 14)], label="dispatch",
      label_xy=(17.5, 15.6))
# Reconciler -> Adapter : verify executor liveness
route([(20, 32.5), (20, 24), (38, 24), (38, 20.2)],
      label="verify executor liveness", label_xy=(29, 25.6))
# Reconciler -> Job Store : reconcile at startup (right corridor of panel)
route([(54, 44), (55.6, 44), (55.6, 62.4), (51, 62.4), (51, 62.85)],
      label="reconcile at startup", label_xy=(55.6, 53), label_rot=90,
      fs=6.2)
# Reconciler -> Delivery Loop : to redelivery (short arrow below the loop)
route([(69.5, 39.5), (69.5, 43.2)], label="to redelivery",
      label_xy=(75.5, 41.3), fs=6.2)
# Adapter -> Job Store : execution-start / terminal events
route([(57.6, 20), (57.6, 68), (54.2, 68)],
      label="execution-start /\nterminal events", label_xy=(57.6, 26.8))
# Delivery Loop -> Muse : deliver result (corridor lane 1)
route([(79, 55), (83.5, 55), (83.5, 83.5), (43, 83.5), (43, 86.3)],
      label="deliver result", label_xy=(83.5, 60), label_rot=90)
# Muse -> Delivery Loop : ACK / NACK (corridor lane 2)
route([(40, 86.5), (40, 81.5), (85.5, 81.5), (85.5, 49), (79.2, 49)],
      label="ACK / NACK", label_xy=(85.5, 73), label_rot=90)
# Adapter -> executors
for cx in (36.25, 46.5, 56.25):
    route([(cx, 8), (cx, 7.15)])
# cron -> Job Store : read-only (dashed, over the top into store top edge)
route([(92, 51), (92, 84.8), (48, 84.8), (48, 76.7)],
      label="read-only", label_xy=(92, 67), dashed=True, label_rot=90)
# cron -> Human : reports unacknowledged jobs (dashed)
route([(100.5, 51), (100.5, 86.3)],
      label="reports jobs that remain\nunacknowledged",
      label_xy=(93.5, 59), dashed=True)

fig.savefig("arch-figure-v2.svg")
fig.savefig("arch-figure-v2.pdf")
print("done")

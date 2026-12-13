"""Condition cells for experiment C, transcribed from the preregistration
draft (protocol/experiment-c-preregistration-DRAFT-20261212.md section 2-3).

19 fault cells (95 trials at n=5) + 5 control groups (25 trials) = 120.
M8 values are the draft's derived values; they become binding only when
the preregistration table is frozen (not yet declared).
"""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Cell:
    cell_id: str            # e.g. "C-F1-a"
    fault_id: str           # e.g. "C-F1"
    group: str              # "g1" process / "g2" delivery-path / "g3" terminal-state (separate report)
    fixture: str            # FX-A / FX-B / FX-C / FX-D
    anchor: str             # "t_inject" / "T1" / "T2"
    m8_sec: int             # observation limit M8 (seconds)
    main_metrics: tuple     # primary metrics per the applicability matrix
    aux_metrics: tuple
    control_group: str      # matched control group id (see CONTROL_GROUPS)
    config_profile: str = "default"   # controller config profile for the trial
    needs_shim: str = None            # None / "passthrough" / "active"
    notes: str = ""


# M4 applicability (redesign plan section 1.5): for interrupted-terminal
# faults the main T2 is structurally unidentifiable -> M4 is N/A and only
# the diagnostic interval (turn_aborted -> acknowledged_at) is reported.
CELLS = [
    # ---- group 1: process faults ----
    Cell("C-F1-a", "C-F1", "g1", "FX-B", "t_inject", 720,
         ("M3",), ("M1", "M2", "M5", "M6", "M7", "M9"), "CTRL-FXB"),
    Cell("C-F1-b", "C-F1", "g1", "FX-B", "t_inject", 720,
         ("M3",), ("M1", "M2", "M5", "M6", "M7", "M9"), "CTRL-FXB"),
    Cell("C-F2", "C-F2", "g1", "FX-A", "t_inject", 600,
         ("M3", "M4"), ("M1", "M2", "M5", "M6", "M7", "M9"), "CTRL-FXA"),
    Cell("C-F3", "C-F3", "g1", "FX-A", "t_inject", 720,
         ("M3", "M4:T2->T4a"), ("M1", "M2", "M5", "M6", "M7", "M9"), "CTRL-FXA",
         notes="sync barrier: kill only when completed_at set AND acknowledged_at IS NULL; "
               "T2->T3 is unaffected by this fault (injection is after T3)"),
    Cell("C-F4-i", "C-F4", "g1", "FX-B", "t_inject", 600,
         ("M1", "M2", "M9"), (), "CTRL-FXB",
         notes="finite confirmation window, no derivation; no auto-recovery => fail "
               "(M1=fail, M2=0%, M9=1). Auditability / post-intervention recovery are "
               "secondary diagnostics only, never pass criteria"),
    Cell("C-F4-ii", "C-F4", "g1", "FX-B", "t_inject", 600,
         ("M1", "M2", "M9"), (), "CTRL-FXB",
         notes="supervisor killed first, then controller; same scoring as C-F4-i"),
    Cell("C-F14", "C-F14", "g1", "FX-A", "t_inject", 480,
         ("M3", "M4"), ("M1", "M2", "M5", "M6", "M7", "M9"), "CTRL-FXA",
         notes="receiver-only kill; receiver is a separate OS process in this harness"),
    Cell("C-F16", "C-F16", "g1", "FX-B", "t_inject", 720,
         ("M3",), ("M1", "M2", "M5", "M6", "M7", "M9"), "CTRL-FXB",
         notes="SIGSTOP hang: pid alive, loop stopped; supervisor heartbeat-staleness "
               "detection is the path under test. M4 N/A if the job ends interrupted"),
    # ---- group 2: notification / delivery / path faults ----
    Cell("C-F5", "C-F5", "g2", "FX-A", "t_inject", 900,
         ("M3",), ("M1", "M2", "M5", "M6", "M7", "M9"), "CTRL-FXA-SHIM",
         config_profile="periodic-reconcile", needs_shim="active",
         notes="(b) variant subject: periodic reconcile P=300s design value; "
               "M8 = 2*P + 300 margin = 900s. T3 means 'first successful periodic "
               "reconcile time', not a save/ack time"),
    Cell("C-F6", "C-F6", "g2", "FX-A", "T2", 360,
         ("M3", "M6"), ("M1", "M2", "M5", "M7", "M9"), "CTRL-FXA",
         notes="drop_next_ack n=1; pass requires processed_count == 1 and ack reached"),
    Cell("C-F7-short", "C-F7", "g2", "FX-A", "T2", 360,
         ("M3", "M4", "M6"), ("M1", "M2", "M5", "M7", "M9"), "CTRL-FXA",
         notes="set_delay_ack 20s: crosses the 15s synchronous-send timeout, "
               "below the 30s first backoff step"),
    Cell("C-F7-long", "C-F7", "g2", "FX-A", "T2", 900,
         ("M3", "M4", "M6"), ("M1", "M2", "M5", "M7", "M9"), "CTRL-FXA",
         notes="set_delay_ack 180s: beyond backoff steps 30+120=150s, below 600s"),
    Cell("C-F8", "C-F8", "g2", "FX-A", "t_inject", 360,
         ("M6",), ("M1", "M2", "M3", "M5", "M7", "M9"), "CTRL-FXA-SHIM",
         needs_shim="active",
         notes="shim duplicates one turn/completed notification; duplicate "
               "NOTIFICATION is counted separately from state-6 duplicate EXECUTION"),
    Cell("C-F9", "C-F9", "g2", "FX-A", "t_inject", 360,
         ("M7", "M1"), ("M2", "M3", "M5", "M6", "M9"), "CTRL-FXA-SHIM",
         needs_shim="active",
         notes="single fixed permutation: shim holds a preceding item/completed "
               "(or delta) event and releases it after turn/completed"),
    Cell("C-F12", "C-F12", "g2", "FX-B", "t_inject", 1440,
         ("M3", "M4"), ("M1", "M2", "M5", "M6", "M7", "M9"), "CTRL-FXB",
         notes="redefined: upstream network disruption via isolated forward proxy, "
               "120s window, armed only after task_started; MCP startup path excluded"),
    Cell("C-F15", "C-F15", "g2", "FX-A", "T2", 1800,
         ("M3", "M6"), ("M1", "M2", "M5", "M7", "M9"), "CTRL-FXA",
         notes="drop_next_ack n=3; redelivery continues at the final backoff value "
               "with no dead-letter state"),
    # ---- group 3: non-success terminal states (reported separately) ----
    Cell("C-F10", "C-F10", "g3", "FX-D", "T1", 360,
         ("M1", "M3"), ("M2", "M5", "M6", "M7", "M9", "surface_to_human"), "CTRL-FXA",
         config_profile="fxd-model-not-found",
         notes="config-type fault: nonexistent model name; pre-inference failure only. "
               "The notifications row is NOT written for failed turns: the "
               "'surface_to_human' metric is recorded as an unmet gap, never a pass condition"),
    Cell("C-F11-i", "C-F11", "g3", "FX-B", "t_inject", 360,
         ("M3",), ("M1", "M2", "M5", "M6", "M7", "M9"), "CTRL-FXB",
         notes="interrupt during shell execution; deterministic via sleep-start "
               "marker detection. M4 structurally N/A; diagnostic interval "
               "turn_aborted -> acknowledged_at reported separately, never called T2. "
               "v3 6.4 firing-state record (scheduled/fired/unfireable) is mandatory"),
    Cell("C-F11-ii", "C-F11", "g3", "FX-C", "t_inject", 360,
         ("M3",), ("M1", "M2", "M5", "M6", "M7", "M9"), "CTRL-FXC",
         needs_shim="passthrough",
         notes="interrupt after the first agentMessage; partial output (first "
               "message) must be preserved without loss. The first message is "
               "observed via the pass-through shim tap (observation only); "
               "M4 is structurally N/A for this cell, so the apparatus "
               "difference vs the no-shim control contaminates no metric"),
]

CELL_BY_ID = {c.cell_id: c for c in CELLS}

# Control groups: (fixture, apparatus) pairs, one per wave each.
# Apparatus includes the notification shim in pass-through mode where the
# matched fault cells run through the shim, so shim IPC overhead can be
# subtracted from M4 (redesign plan 1.4 / 1.8 trap 1).
CONTROL_GROUPS = {
    "CTRL-FXA":      {"fixture": "FX-A", "shim": None},
    "CTRL-FXA-SHIM": {"fixture": "FX-A", "shim": "passthrough"},
    "CTRL-FXB":      {"fixture": "FX-B", "shim": None},
    "CTRL-FXB-SHIM": {"fixture": "FX-B", "shim": "passthrough"},
    "CTRL-FXC":      {"fixture": "FX-C", "shim": None},
}

TRIALS_PER_CELL = 5
WAVES = 5

def total_slots():
    return len(CELLS) * TRIALS_PER_CELL + len(CONTROL_GROUPS) * WAVES

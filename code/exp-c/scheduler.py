"""W7: randomized wave scheduler, trial ledger, classification, summary.

Wave = one repetition of every condition cell (19) + one of each
matched control group (5) = 24 trials, order randomized with a fixed
seed; 5 waves = 120 trials (preregistration draft 0.5 / 3).

Trial classification (draft 0.4) is fixed here:
  recovered / recovery_failed -> counted in the denominator
  injection_not_established / measurement_fault -> excluded; ONE retry
      may be appended at the end of the final wave
  natural_restart -> reported separately, counted as neither
Quota stoppages follow v3 5.9 (handled by the runner's quota driver in
real runs; a stopped trial is 'not yet submitted', never a result).
"""
import json, os, random, statistics

from cells import CELLS, CELL_BY_ID, CONTROL_GROUPS, WAVES

SCHEDULER_SEED = 20261212  # fixed at preregistration freeze

# classification labels
RECOVERED = "recovered"
RECOVERY_FAILED = "recovery_failed"
INJECTION_NOT_ESTABLISHED = "injection_not_established"
MEASUREMENT_FAULT = "measurement_fault"
NATURAL_RESTART = "natural_restart"
RETRYABLE = (INJECTION_NOT_ESTABLISHED, MEASUREMENT_FAULT)


def build_schedule(seed=SCHEDULER_SEED, waves=WAVES):
    trials = []
    for wave in range(1, waves + 1):
        wave_trials = []
        for cell in CELLS:
            wave_trials.append({
                "trial_id": f"{cell.cell_id}-w{wave}", "wave": wave,
                "kind": "fault", "cell_id": cell.cell_id,
                "fault_id": cell.fault_id, "fixture": cell.fixture,
                "config_profile": cell.config_profile,
                "needs_shim": cell.needs_shim, "m8_sec": cell.m8_sec,
                "anchor": cell.anchor, "is_retry": False})
        for group_id, spec in CONTROL_GROUPS.items():
            wave_trials.append({
                "trial_id": f"{group_id}-w{wave}", "wave": wave,
                "kind": "control", "cell_id": None, "control_group": group_id,
                "fault_id": None, "fixture": spec["fixture"],
                "config_profile": "default",
                "needs_shim": spec["shim"], "m8_sec": None,
                "anchor": None, "is_retry": False})
        random.Random(seed * 1000 + wave).shuffle(wave_trials)
        trials.extend(wave_trials)
    return trials


def plan_retries(ledger_records, schedule):
    """One retry per (cell, wave) occurrence classified retryable,
    appended after the final wave (draft 0.4)."""
    by_id = {t["trial_id"]: t for t in schedule}
    retries = []
    seen = set()
    for rec in ledger_records:
        if rec.get("classification") in RETRYABLE:
            base = by_id.get(rec["trial_id"])
            if base and base["kind"] == "fault" and base["trial_id"] not in seen:
                seen.add(base["trial_id"])
                retry = dict(base)
                retry["trial_id"] = base["trial_id"] + "-retry1"
                retry["is_retry"] = True
                retry["wave"] = WAVES + 1
                retries.append(retry)
    return retries


class TrialLedger:
    """Append-only JSONL ledger; every submission (including failed
    submissions) is recorded (GPT condition, redesign plan 5.3)."""

    def __init__(self, path):
        self.path = path
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    def append(self, record):
        with open(self.path, "a") as f:
            f.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")

    def records(self):
        if not os.path.exists(self.path):
            return []
        with open(self.path) as f:
            return [json.loads(line) for line in f if line.strip()]


def classify(injection, metrics, observation_complete=True,
             natural_restart=False):
    """Map a finished trial to its draft-0.4 classification."""
    if natural_restart:
        return NATURAL_RESTART
    if injection is not None and not injection.get("established", False):
        return INJECTION_NOT_ESTABLISHED
    if not observation_complete or metrics is None:
        return MEASUREMENT_FAULT
    return RECOVERED if metrics.get("recovered") else RECOVERY_FAILED


def summarize(records):
    """Per-cell summary in the DD section 3 report shape: counts by
    classification, M3 median/max, M5/M6/M7 totals, M9 presence, M2.
    Fallen and unexecuted conditions are never dropped from the table."""
    per_cell = {}
    for cell in CELLS:
        per_cell[cell.cell_id] = {
            "fault_id": cell.fault_id, "group": cell.group,
            "submitted": 0, "recovered": 0, "recovery_failed": 0,
            "injection_not_established": 0, "measurement_fault": 0,
            "natural_restart": 0, "auto_recovered": 0,
            "M3_sec_values": [], "M5": 0, "M6_logical_duplication": 0,
            "M7": 0, "M9_total": 0}
    controls = {}
    for rec in records:
        if rec.get("kind") == "control":
            controls.setdefault(rec.get("control_group"), []).append(rec)
            continue
        cell_id = rec.get("cell_id")
        if cell_id not in per_cell:
            continue
        s = per_cell[cell_id]
        s["submitted"] += 1
        cls = rec.get("classification")
        if cls in s:
            s[cls] += 1
        m = rec.get("metrics") or {}
        if m.get("auto_recovered"):
            s["auto_recovered"] += 1
        if m.get("M3_sec") is not None:
            s["M3_sec_values"].append(m["M3_sec"])
        s["M5"] += m.get("M5", 0)
        if (m.get("M6") or {}).get("logical_duplication"):
            s["M6_logical_duplication"] += 1
        s["M7"] += m.get("M7", 0)
        s["M9_total"] += m.get("M9", 0)
    for s in per_cell.values():
        denom = s["recovered"] + s["recovery_failed"]
        s["M2_auto_recovery_rate"] = (s["auto_recovered"] / denom) if denom else None
        vals = s.pop("M3_sec_values")
        s["M3_median"] = statistics.median(vals) if vals else None
        s["M3_max"] = max(vals) if vals else None
    return {"per_cell": per_cell,
            "controls": {k: len(v) for k, v in controls.items()},
            "total_records": len(records)}

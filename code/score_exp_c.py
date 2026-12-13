#!/usr/bin/env python3
"""Postrun scoring for experiment C (fault-tolerance evaluation).

Independently re-derives metrics M1-M9 for every trial from PRIMARY
records (store job row, injection record, receiver DB, execution-side
rollout) and aggregates them into the per-fault result table that
underlies manuscript Table 6. It does NOT trust the metrics block the
harness embedded in the ledger at runtime; disagreements between the
embedded block and this re-derivation are reported as discrepancies
for the pre-lock reconciliation checklist.

Definitions follow the preregistration table (FREEZE-READY section 2,
M1-M9 canonical definitions + the time-anchor table). All values that
depend on the preregistration text (anchors, M8 limits, control
matching, per-cell special rules) live in a params JSON
(default: drills/exp-c-scoring-params-20261212.json) so that a diff
against the final frozen version only requires replacing that file.

Anything whose interpretation is not uniquely determined by the
registered definitions is NOT decided in code: it is emitted in the
manual-review list (manual-review.md) instead.

Usage:
  python3 drills/score_exp_c.py \
    --ledger [MASKED]<run_id>/ledger.jsonl \
    --trials-root [MASKED]<run_id>/trials \
    --out [MASKED]<date>
"""
import argparse
import csv
import hashlib
import io
import json
import os
import sqlite3
import statistics
import sys
from datetime import datetime, timezone

TERMINAL = ("completed", "failed", "interrupted", "usage_limited", "unknown")
EXCLUDED_CLASSIFICATIONS = ("injection_failed", "measurement_fault")
NATURAL_CLASSIFICATIONS = ("natural_restart",)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_iso(ts):
    if ts is None:
        return None
    if isinstance(ts, (int, float)):
        return float(ts)
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
    except Exception:
        return None


# ---------------------------------------------------------------- rollout
def read_rollout(sessions_root, thread_id, turn_id):
    """Return dict with the execution side's terminal facts for a turn:
    {status, t_terminal, t_aborted, n_task_complete}. Mirrors the fixed
    RolloutReader semantics (a failed turn also ends in task_complete,
    with payload.error set) and additionally returns timestamps, which
    the anchor table needs for T2."""
    out = {"status": None, "t_terminal": None, "t_aborted": None,
           "n_task_complete": 0, "found": False}
    if not thread_id or not os.path.isdir(sessions_root):
        return out
    path = None
    for dirpath, _dirs, files in os.walk(sessions_root):
        for name in files:
            if thread_id in name and name.endswith(".jsonl"):
                path = os.path.join(dirpath, name)
                break
        if path:
            break
    if not path:
        return out
    out["found"] = True
    try:
        with open(path) as f:
            for line in f:
                try:
                    obj = json.loads(line)
                except Exception:
                    continue
                payload = obj.get("payload") or {}
                if payload.get("turn_id") not in (turn_id, None):
                    continue
                t = payload.get("type")
                ts = parse_iso(obj.get("timestamp"))
                if t == "task_complete":
                    out["n_task_complete"] += 1
                    out["status"] = "failed" if payload.get("error") else "completed"
                    out["t_terminal"] = ts
                elif t == "turn_aborted":
                    out["status"] = "interrupted"
                    out["t_aborted"] = ts
    except Exception:
        return {"status": None, "t_terminal": None, "t_aborted": None,
                "n_task_complete": 0, "found": False}
    return out


# ---------------------------------------------------------------- trial DBs
def read_receiver(trial_dir, job_id):
    """Receiver-side primary record: inbox rows (saved, T4a, duplicate
    deliveries) and processed_log count. Returns None when the trial
    directory or DB is unavailable."""
    if not trial_dir:
        return None
    path = os.path.join(trial_dir, "receiver.db")
    if not os.path.exists(path):
        return None
    try:
        db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        rows = db.execute(
            "SELECT received_at FROM inbox WHERE job_id=? ORDER BY received_at",
            (job_id,)).fetchall()
        processed = db.execute(
            "SELECT COUNT(*) FROM processed_log WHERE job_id=?",
            (job_id,)).fetchone()[0]
        db.close()
    except Exception:
        return None
    return {"saved": len(rows) > 0,
            "t4a": rows[0][0] if rows else None,
            "duplicate_deliveries": max(0, len(rows) - 1),
            "processed_count": processed}


def read_store_extras(trial_dir, job_id):
    """Store-side extras from the trial's acl.db: duplicate job rows for
    the same job_id and whether a notifications row exists (C-F10
    surface-to-human indicator)."""
    out = {"duplicate_job_rows": None, "notification_written": None}
    if not trial_dir:
        return out
    path = os.path.join(trial_dir, "acl.db")
    if not os.path.exists(path):
        return out
    try:
        db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        out["duplicate_job_rows"] = max(0, db.execute(
            "SELECT COUNT(*) FROM jobs WHERE job_id=?", (job_id,)).fetchone()[0] - 1)
        try:
            out["notification_written"] = db.execute(
                "SELECT COUNT(*) FROM notifications WHERE job_id=?",
                (job_id,)).fetchone()[0] > 0
        except Exception:
            out["notification_written"] = None
        db.close()
    except Exception:
        pass
    return out


def read_reconcile_first(trial_dir, after_ts):
    """C-F5 diagnostic: first periodic-reconcile cycle recorded at or
    after the injection instant (trial dir reconcile-cycles.jsonl)."""
    if not trial_dir:
        return None
    path = os.path.join(trial_dir, "reconcile-cycles.jsonl")
    if not os.path.exists(path):
        return None
    best = None
    try:
        with open(path) as f:
            for line in f:
                try:
                    rec = json.loads(line)
                except Exception:
                    continue
                ts = rec.get("at") or rec.get("timestamp") or rec.get("ts")
                ts = parse_iso(ts)
                if ts is not None and ts >= after_ts and (best is None or ts < best):
                    best = ts
    except Exception:
        return None
    return best


# ---------------------------------------------------------------- scoring
def score_trial(rec, cell, trials_root, sessions_root, manual):
    trial_id = rec.get("trial_id")
    trial_dir = os.path.join(trials_root, trial_id) if trials_root else None
    if trial_dir and not os.path.isdir(trial_dir):
        trial_dir = None
    job = rec.get("job_final") or {}
    injection = rec.get("injection") or {}
    job_id = rec.get("job_id") or job.get("job_id")
    out = {"trial_id": trial_id, "cell_id": rec.get("cell_id"),
           "fault_id": cell["fault_id"] if cell else None,
           "kind": rec.get("kind"), "wave": rec.get("wave"),
           "is_retry": bool(rec.get("is_retry")),
           "ledger_classification": rec.get("classification")}

    if not job or rec.get("classification") is None:
        manual.append({"trial_id": trial_id, "item": "MR-DYN-incomplete",
                       "detail": "ledger record lacks job_final and/or a "
                                 "classification (interrupted write or "
                                 "aborted attempt). Per the driver design "
                                 "an unrecorded trial counts as not "
                                 "implemented; resolve at reconciliation "
                                 "check 2 before locking"})

    rollout = read_rollout(sessions_root, job.get("thread_id"), job.get("turn_id"))
    real_status = rollout["status"] if rollout["found"] else None
    out["real_terminal_status"] = real_status
    out["real_terminal_unknown"] = real_status is None
    t2 = rollout["t_terminal"] if rollout["status"] in ("completed", "failed") else None

    recv = read_receiver(trial_dir, job_id) if job_id else None
    extras = read_store_extras(trial_dir, job_id) if job_id else {
        "duplicate_job_rows": None, "notification_written": None}
    if recv is None:
        # Fall back to the job row's own delivery fields; provenance is
        # recorded because processed_count cannot be re-derived then.
        recv = {"saved": job.get("delivered_at") is not None,
                "t4a": job.get("delivered_at"),
                "duplicate_deliveries": 0,
                "processed_count": None}
        out["receiver_provenance"] = "job_row_fallback"
        manual.append({"trial_id": trial_id, "item": "MR-DYN-receiver",
                       "detail": "receiver.db not available; saved/T4a taken "
                                 "from the job row and processed_count is "
                                 "underdetermined (M6 pass/fail for cells "
                                 "requiring processed_count==1 cannot be "
                                 "mechanically settled)"})
    else:
        out["receiver_provenance"] = "receiver.db"

    saved = bool(recv["saved"])
    processed_count = recv["processed_count"]
    dup_rows = extras["duplicate_job_rows"]
    dup_exec = max(0, rollout["n_task_complete"] - 1) if rollout["found"] else None
    if dup_exec is None:
        manual.append({"trial_id": trial_id, "item": "MR-DYN-dup-exec",
                       "detail": "rollout not found; duplicate EXECUTION "
                                 "(state-6) cannot be re-derived"})
    logical_dup = bool((processed_count is not None and processed_count > 1)
                       or (dup_rows or 0) > 0 or (dup_exec or 0) > 0)

    # anchors (FREEZE-READY anchor table naming)
    anchors = {"T1": job.get("created_at"), "T2": t2,
               "T3": job.get("completed_at"), "T4a": recv["t4a"],
               "ACK": job.get("acknowledged_at"),
               "t_inject": injection.get("t_inject")}
    out["anchors"] = anchors
    anchor_name = cell["anchor"] if cell else None
    anchor = anchors.get(anchor_name)
    ack = anchors["ACK"]
    within = (anchor is not None and ack is not None
              and (ack - anchor) <= cell["m8_sec"]) if cell else False

    state_consistent = bool(job) and job.get("state") in TERMINAL and (
        real_status is None or job.get("turn_status") == real_status)
    if real_status is None and job:
        # Same convention as the harness: with no independent channel,
        # consistency is assessed on the recorded state alone and M7
        # counts only positively observed disagreements.
        state_consistent = job.get("state") in TERMINAL

    human = rec.get("human_interventions")
    if human is None:
        human = 0
        if cell and "auto_recovery_only" in cell.get("special", []):
            manual.append({"trial_id": trial_id, "item": "MR-1",
                           "detail": "C-F4 scoring M9=1 (post-window "
                                     "intervention recovery performed) "
                                     "depends on the operator record; the "
                                     "ledger carries no human_interventions "
                                     "field for this trial"})

    recovered = bool(state_consistent and saved and ack is not None
                     and not logical_dup and within)
    if cell and "processed_count_must_be_1" in cell.get("special", []):
        if processed_count is None:
            manual.append({"trial_id": trial_id, "item": "MR-DYN-pc1",
                           "detail": "cell requires processed_count == 1 "
                                     "but processed_count is underdetermined"})
        else:
            recovered = recovered and processed_count == 1
    if cell and "auto_recovery_only" in cell.get("special", []):
        recovered = recovered and human == 0

    out["M1"] = 1 if recovered else 0
    out["recovered"] = recovered
    out["within_m8"] = within
    # M3: anchor -> ACK arrival (C-F5 routes via its special T3; the
    # registered M3 endpoints are t_inject -> acknowledged_at).
    out["M3_sec"] = (ack - anchor) if (anchor is not None and ack is not None) else None
    if cell and "no_m3_m4" in cell.get("special", []):
        out["M3_sec"] = None
    # Late recovery diagnostic (section 0.4): completion of (a)-(d)
    # observed after M8 does not change the verdict.
    out["late_recovery"] = bool(not within and ack is not None
                                and anchor is not None
                                and state_consistent and saved and not logical_dup)
    out["late_recovery_sec"] = ((ack - anchor) if out["late_recovery"] else None)
    # M4 intervals (fault side); control comparison happens in aggregate.
    out["interval_t2_t3"] = ((anchors["T3"] - t2) if (t2 is not None and anchors["T3"] is not None) else None)
    out["interval_t2_t4a"] = ((anchors["T4a"] - t2) if (t2 is not None and anchors["T4a"] is not None) else None)
    m4mode = cell.get("m4") if cell else None
    if m4mode in ("na_structural", "not_constructed", "none"):
        out["interval_t2_t3"] = None
        out["interval_t2_t4a"] = None
    elif m4mode == "t2_t4a_only":
        out["interval_t2_t3"] = None
    elif m4mode == "conditional_on_completed_terminal" \
            and real_status != "completed":
        # C-F16: M4 is structurally N/A when the job ends interrupted;
        # with a completed terminal it is reported as a reference value.
        out["interval_t2_t3"] = None
        out["interval_t2_t4a"] = None
    # Diagnostic interval for interrupted terminals (never called T2).
    if rollout["t_aborted"] is not None and ack is not None:
        out["diagnostic_turn_aborted_to_ack_sec"] = ack - rollout["t_aborted"]
    # M5: completed job whose result is not durably saved receiver-side.
    out["M5"] = 1 if (job and job.get("state") == "completed" and not saved) else 0
    if out["M5"]:
        manual.append({"trial_id": trial_id, "item": "MR-5",
                       "detail": "M5 loss: split into 'not saved within "
                                 "observation window' vs 'irreversible loss' "
                                 "(section 6) requires a post-window "
                                 "re-check of the receiver store"})
    # M6: logical duplication only; physical attempts are events.
    out["M6"] = {"physical_send_attempts": job.get("delivery_attempts"),
                 "duplicate_deliveries": recv["duplicate_deliveries"],
                 "processed_count": processed_count,
                 "duplicate_job_rows": dup_rows,
                 "duplicate_executions": dup_exec,
                 "logical_duplication": logical_dup}
    # M7: final state positively disagrees with the real terminal, or
    # the job is still unknown at observation end.
    inconsistent = bool((real_status is not None and job and
                         job.get("turn_status") != real_status)
                        or (job and job.get("state") == "unknown"))
    out["M7"] = 1 if inconsistent else 0
    out["M7_detail"] = ({"recorded_state": job.get("state") if job else None,
                         "recorded_turn_status": job.get("turn_status") if job else None,
                         "real_terminal_status": real_status}
                        if inconsistent else None)
    out["M9"] = human
    out["auto_recovered"] = bool(recovered and human == 0)
    # C-F10: surface-to-human is a separate indicator, never a pass input.
    if cell and "surface_to_human_gap" in cell.get("special", []):
        nw = extras["notification_written"]
        out["surface_to_human"] = {"satisfied": bool(nw), "gap": not bool(nw),
                                   "provenance": "acl.db" if nw is not None else "unavailable"}
    # C-F5 diagnostic: first successful reconcile instant (special T3).
    if cell and "t3_means_first_successful_reconcile" in cell.get("special", []):
        first = read_reconcile_first(trial_dir, injection.get("t_inject") or 0)
        out["cf5_first_reconcile_at"] = first
        if first is None:
            manual.append({"trial_id": trial_id, "item": "MR-CF5-T3",
                           "detail": "C-F5 special T3 (first successful "
                                     "periodic-reconcile instant) could not "
                                     "be identified from reconcile-cycles "
                                     "records in the trial directory"})
    # Cross-check against the harness-embedded metrics, when present.
    emb = rec.get("metrics")
    if emb:
        disc = []
        if emb.get("M1") is not None and emb["M1"] != out["M1"]:
            disc.append(f"M1 embedded={emb['M1']} rescored={out['M1']}")
        if emb.get("M7") is not None and emb["M7"] != out["M7"]:
            disc.append(f"M7 embedded={emb['M7']} rescored={out['M7']}")
        if emb.get("M3_sec") is not None and out["M3_sec"] is not None \
                and abs(emb["M3_sec"] - out["M3_sec"]) > 1.0:
            disc.append(f"M3 embedded={emb['M3_sec']:.2f} rescored={out['M3_sec']:.2f}")
        if disc:
            out["embedded_discrepancies"] = disc
    return out


def median_max(vals):
    vals = [v for v in vals if v is not None]
    if not vals:
        return (None, None, 0)
    return (statistics.median(vals), max(vals), len(vals))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", required=True)
    ap.add_argument("--trials-root", default=None,
                    help="directory holding one subdirectory per trial_id")
    ap.add_argument("--sessions-root", default=os.path.expanduser("~/.codex/sessions"))
    ap.add_argument("--params", default=os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "exp-c-scoring-params-20261212.json"))
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    with open(args.params) as f:
        params = json.load(f)
    cells = params["cells"]
    trials_per_cell = params.get("trials_per_cell", 5)

    records = []
    with open(args.ledger) as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))

    manual = []
    scored = []
    for rec in records:
        cell = cells.get(rec.get("cell_id") or "")
        if rec.get("kind") == "fault" and cell is None:
            manual.append({"trial_id": rec.get("trial_id"), "item": "MR-DYN-cell",
                           "detail": f"cell_id {rec.get('cell_id')} not in params; "
                                     "trial not scored"})
            continue
        scored.append(score_trial(rec, cell, args.trials_root,
                                  args.sessions_root, manual))

    # ---- M4: fault intervals vs matched-control medians ----------------
    control_intervals = {}
    for s in scored:
        if s["kind"] == "control":
            g = None
            for rec in records:
                if rec.get("trial_id") == s["trial_id"]:
                    g = rec.get("control_group")
            if g:
                control_intervals.setdefault(g, {"t2_t3": [], "t2_t4a": []})
                if s["interval_t2_t3"] is not None:
                    control_intervals[g]["t2_t3"].append(s["interval_t2_t3"])
                if s["interval_t2_t4a"] is not None:
                    control_intervals[g]["t2_t4a"].append(s["interval_t2_t4a"])

    def m4_block(fault_scores, group, key):
        fvals = [s[key] for s in fault_scores if s[key] is not None]
        cvals = control_intervals.get(group, {}).get(
            "t2_t3" if key == "interval_t2_t3" else "t2_t4a", [])
        if not fvals or not cvals:
            return {"n_fault": len(fvals), "n_control": len(cvals),
                    "median_diff": None, "max_diff": None}
        cmed = statistics.median(cvals)
        diffs = [v - cmed for v in fvals]
        return {"n_fault": len(fvals), "n_control": len(cvals),
                "control_median": cmed,
                "median_diff": statistics.median(diffs), "max_diff": max(diffs)}

    # ---- per-cell aggregation ------------------------------------------
    cell_rows = []
    for cell_id, cell in cells.items():
        ts = [s for s in scored if s.get("cell_id") == cell_id]
        denom = [s for s in ts
                 if s["ledger_classification"] not in EXCLUDED_CLASSIFICATIONS
                 and s["ledger_classification"] not in NATURAL_CLASSIFICATIONS
                 and s["ledger_classification"] is not None]
        excluded = [s for s in ts if s["ledger_classification"] in EXCLUDED_CLASSIFICATIONS]
        natural = [s for s in ts if s["ledger_classification"] in NATURAL_CLASSIFICATIONS]
        unclassified = [s for s in ts if s["ledger_classification"] is None]
        n_succ = sum(1 for s in denom if s["M1"] == 1)
        n_fail = sum(1 for s in denom if s["M1"] == 0)
        # Retried chains: an injection-failed original followed by a
        # retry record is one chain, not two missing repetitions.
        n_retried_chains = sum(1 for s in excluded
                               if any(r["is_retry"] for r in ts))
        not_done = trials_per_cell - (len(denom) + len(natural)
                                      + len(unclassified)
                                      + (len(excluded) - n_retried_chains))
        m3_med, m3_max, _ = median_max([s["M3_sec"] for s in denom])
        auto = sum(1 for s in denom if s["auto_recovered"])
        grp = cell["control_group"]
        cell_rows.append({
            "cell_id": cell_id, "fault_id": cell["fault_id"], "group": cell["group"],
            "n_trials_recorded": len(ts), "denominator": len(denom),
            "success": n_succ, "failure": n_fail,
            "excluded_injection_or_measurement": len(excluded),
            "natural_restart": len(natural),
            "unclassified_records": len(unclassified),
            "not_implemented": max(0, not_done),
            "late_recoveries": sum(1 for s in denom if s["late_recovery"]),
            "M2_auto_recovery_rate": (auto / len(denom)) if denom else None,
            "M3_median_sec": m3_med, "M3_max_sec": m3_max,
            "M5_count": sum(s["M5"] for s in denom),
            "M6_logical_dup_count": sum(1 for s in denom if s["M6"]["logical_duplication"]),
            "M7_count": sum(s["M7"] for s in denom),
            "M9_any": any(s["M9"] for s in denom),
            "M4_t2_t3": m4_block(denom, grp, "interval_t2_t3"),
            "M4_t2_t4a": m4_block(denom, grp, "interval_t2_t4a"),
        })

    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "scores.jsonl"), "w") as f:
        for s in scored:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")

    # ---- Table 6 draft (md + csv) --------------------------------------
    def fmt(v, nd=2):
        if v is None:
            return "—"
        if isinstance(v, float):
            return f"{v:.{nd}f}"
        return str(v)

    def table_for(group_ids, title):
        lines = [f"### {title}", "",
                 "| fault | セル | 試行（分母） | 成功 | 失敗 | 未実施 | 除外（注入不成立・計測故障） | 自然再起動 | 期限後回収 | M2 自動復旧率 | M3 中央値（秒） | M3 最大（秒） | M5 | M6 論理的重複 | M7 | M9 |",
                 "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        by_fault = {}
        for r in cell_rows:
            if r["group"] in group_ids:
                by_fault.setdefault(r["fault_id"], []).append(r)
        for fault, rows in by_fault.items():
            for r in rows:
                lines.append(
                    f"| {fault} | {r['cell_id']} | {r['denominator']} | {r['success']} | "
                    f"{r['failure']} | {r['not_implemented']} | "
                    f"{r['excluded_injection_or_measurement']} | {r['natural_restart']} | "
                    f"{r['late_recoveries']} | {fmt(r['M2_auto_recovery_rate'])} | "
                    f"{fmt(r['M3_median_sec'])} | {fmt(r['M3_max_sec'])} | {r['M5_count']} | "
                    f"{r['M6_logical_dup_count']} | {r['M7_count']} | "
                    f"{'あり' if r['M9_any'] else 'なし'} |")
        lines.append("")
        return lines

    md = ["# Table 6 下地（実験C 結果表・自動生成）", "",
          "生成元: drills/score_exp_c.py。数値は一次記録からの再導出であり、"
          "台帳埋め込み metrics との不一致は scores.jsonl の "
          "embedded_discrepancies と突合チェックリストで扱う。", ""]
    md += table_for(("g1", "g2"), "群1・群2（基盤障害）")
    md += table_for(("g3",), "群3（非成功終端状態・別掲）")
    md += ["### M4（対照との差、中央値／最大・秒）", "",
           "| セル | T2→T3 中央値差 | T2→T3 最大差 | T2→T4a 中央値差 | T2→T4a 最大差 |",
           "|---|---|---|---|---|"]
    for r in cell_rows:
        md.append(f"| {r['cell_id']} | {fmt(r['M4_t2_t3']['median_diff'])} | "
                  f"{fmt(r['M4_t2_t3']['max_diff'])} | {fmt(r['M4_t2_t4a']['median_diff'])} | "
                  f"{fmt(r['M4_t2_t4a']['max_diff'])} |")
    md.append("")
    with open(os.path.join(args.out, "table6-draft.md"), "w") as f:
        f.write("\n".join(md))

    with open(os.path.join(args.out, "table6-draft.csv"), "w", newline="") as f:
        w = csv.writer(f)
        keys = ["cell_id", "fault_id", "group", "n_trials_recorded", "denominator",
                "success", "failure", "excluded_injection_or_measurement",
                "natural_restart", "not_implemented", "late_recoveries",
                "M2_auto_recovery_rate", "M3_median_sec", "M3_max_sec",
                "M5_count", "M6_logical_dup_count", "M7_count", "M9_any"]
        w.writerow(keys)
        for r in cell_rows:
            w.writerow([r[k] for k in keys])

    # ---- manual-review list --------------------------------------------
    static_items = [
        {"trial_id": "(all)", "item": "MR-1",
         "detail": "C-F4-i/ii: M9=1 の確定（窓終了後の介入回収を実施したか）は"
                   "オペレーター記録に依存する。台帳に human_interventions が"
                   "無い試行は人手で確定する"},
        {"trial_id": "(all)", "item": "MR-2",
         "detail": "自然再起動の発生（§0.4 の別分類）の判定はラン側の検出記録に"
                   "依存する。台帳 classification と監督記録の突合が要る"},
        {"trial_id": "(all)", "item": "MR-3",
         "detail": "実施中に自然発生した状態 3-Q（usage_limited）事象の §5.9 "
                   "手続き上の分類と、該当試行の帰属（試行の成否に数えない扱い"
                   "との整合）は人手で確定する"},
        {"trial_id": "(all)", "item": "MR-4",
         "detail": "C-F11 の部分成果物（第1メッセージ等）の「有無と扱い」の"
                   "記録文面は実績記述であり、機械判定の対象外"},
        {"trial_id": "(all)", "item": "MR-6",
         "detail": "打ち切り規則 §4.1 の適用判定（T_cap 到達の有無と wave "
                   "完遂境界）はラン全体の時系列に依存し、試行単位の採点では"
                   "確定しない。突合チェックリスト側で扱う"},
    ]
    all_manual = static_items + manual
    with open(os.path.join(args.out, "manual-review.md"), "w") as f:
        f.write("# 要人手判定一覧（実験C ポストラン）\n\n"
                "定義の解釈が一意に定まらない箇所はコードで決めず、ここに"
                "一覧化する。静的項目（MR-1〜MR-6）は全ラン共通、動的項目"
                "（MR-DYN-*、MR-5、MR-CF5-T3）は試行ごとに発生したもの。\n\n")
        for m in all_manual:
            f.write(f"- [{m['item']}] trial={m['trial_id']}: {m['detail']}\n")

    manifest = {
        "tool": "drills/score_exp_c.py",
        "ledger": args.ledger,
        "ledger_sha256": sha256_file(args.ledger),
        "params": args.params,
        "params_sha256": sha256_file(args.params),
        "params_version": params.get("params_version"),
        "n_records": len(records),
        "n_scored": len(scored),
        "discrepancy_trials": [s["trial_id"] for s in scored
                               if s.get("embedded_discrepancies")],
        "manual_review_items": len(all_manual),
    }
    with open(os.path.join(args.out, "scoring-manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(json.dumps(manifest, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

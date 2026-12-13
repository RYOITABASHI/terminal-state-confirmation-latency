"""Metric computation for experiment C trials (DD section 3 definitions,
preregistration draft sections 0.2 / 2 / 6).

Inputs are plain records (store job row, receiver info, injection
record, the execution side's real terminal status), so every function
is unit-testable without processes.

Common recovery definition (draft 0.2): within M8, with no human
intervention, ALL of
  (a) the job's final state is fixed and agrees with the execution
      side's real terminal state,
  (b) the completed job's result is durably saved on the receiver side,
  (c) the ACK is reached (acknowledged_at set),
  (d) no LOGICAL duplication (draft section 6: double processing /
      multiple job rows / duplicate execution; physical retransmission
      and duplicate reception absorbed by idempotency are recorded as
      events, not logical duplication).
"""
import statistics

TERMINAL = ("completed", "failed", "interrupted", "usage_limited", "unknown")


def anchor_time(cell, job, injection):
    """Resolve the M3/M8 anchor instant for a cell."""
    if cell.anchor == "t_inject":
        return injection.get("t_inject")
    if cell.anchor == "T1":
        return job.get("created_at") if job else None
    if cell.anchor == "T2":
        # T2 = task_complete time; the store's completed_at is the
        # recorded finalization instant used as its mechanical proxy.
        return job.get("completed_at") if job else None
    raise ValueError(cell.anchor)


def compute_trial_metrics(cell, job, receiver_info, injection,
                          real_terminal_status, human_interventions=0,
                          notification_written=None):
    """receiver_info: {saved: bool, processed_count: int,
    duplicate_deliveries: int, duplicate_job_rows: int,
    duplicate_executions: int}"""
    out = {"cell_id": cell.cell_id, "fault_id": cell.fault_id}
    acked_at = job.get("acknowledged_at") if job else None
    anchor = anchor_time(cell, job, injection)
    recovery_time = acked_at
    within = (anchor is not None and recovery_time is not None
              and (recovery_time - anchor) <= cell.m8_sec)

    # If the execution side's real terminal status could not be obtained
    # from an independent channel (shim tap log / rollout), consistency
    # is assessed on the recorded state alone and flagged; M7 then counts
    # only positively observed disagreements.
    out["real_terminal_unknown"] = real_terminal_status is None
    if real_terminal_status is None:
        state_consistent = bool(job) and job.get("state") in TERMINAL
    else:
        state_consistent = bool(job) and job.get("turn_status") == real_terminal_status \
            and job.get("state") in TERMINAL
    saved = bool(receiver_info and receiver_info.get("saved"))
    logical_dup = bool(receiver_info and (
        (receiver_info.get("processed_count") or 0) > 1
        or (receiver_info.get("duplicate_job_rows") or 0) > 0
        or (receiver_info.get("duplicate_executions") or 0) > 0))

    recovered = bool(state_consistent and saved and acked_at is not None
                     and not logical_dup and within)
    out["M1"] = 1 if recovered else 0
    out["recovered"] = recovered
    # M3: anchor -> recovery completion (ACK arrival), fault-definition side.
    out["M3_sec"] = (recovery_time - anchor) if (anchor is not None
                                                 and recovery_time is not None) else None
    out["within_m8"] = within
    # M5: result loss - completed job whose result is not saved receiver-side.
    out["M5"] = 1 if (job and job.get("state") == "completed" and not saved) else 0
    # M6: three layers kept separate (draft section 6).
    out["M6"] = {
        "physical_send_attempts": (receiver_info or {}).get("send_attempts"),
        "duplicate_deliveries": (receiver_info or {}).get("duplicate_deliveries", 0),
        "processed_count": (receiver_info or {}).get("processed_count", 0),
        "duplicate_job_rows": (receiver_info or {}).get("duplicate_job_rows", 0),
        "duplicate_executions": (receiver_info or {}).get("duplicate_executions", 0),
        "logical_duplication": logical_dup,
    }
    # M7: state inconsistency - final state positively disagrees with
    # the real terminal, or the job is still unknown at observation end.
    inconsistent = ((real_terminal_status is not None and not state_consistent)
                    or (job and job.get("state") == "unknown"))
    out["M7"] = 1 if inconsistent else 0
    out["M7_detail"] = ({"recorded_state": job.get("state") if job else None,
                         "recorded_turn_status": job.get("turn_status") if job else None,
                         "real_terminal_status": real_terminal_status}
                        if inconsistent else None)
    # M9: human interventions for recovery (designed-in human involvement
    # such as approval responses is excluded by the caller).
    out["M9"] = human_interventions
    out["auto_recovered"] = recovered and human_interventions == 0
    # C-F10 only: surfacing to a human is a separate indicator; for failed
    # turns the notifications row is not written, so this is recorded as
    # an unmet gap and is never part of the pass criteria.
    if "surface_to_human" in cell.main_metrics + cell.aux_metrics:
        out["surface_to_human"] = {
            "satisfied": bool(notification_written),
            "gap": not bool(notification_written)}
    return out


def m4_summary(fault_intervals, control_intervals):
    """M4: per-trial interval differences vs matched controls, reported
    as median and max of (fault - control median). No tolerance band is
    applied (DD section 3)."""
    if not fault_intervals or not control_intervals:
        return {"n_fault": len(fault_intervals), "n_control": len(control_intervals),
                "median_diff": None, "max_diff": None}
    cmed = statistics.median(control_intervals)
    diffs = [v - cmed for v in fault_intervals]
    return {"n_fault": len(fault_intervals), "n_control": len(control_intervals),
            "control_median": cmed, "median_diff": statistics.median(diffs),
            "max_diff": max(diffs)}

"""Fixtures FX-A..FX-D for experiment C.

Prompt texts are the verbatim proposals fixed in
protocol/experiment-c-preregistration-openpoints-20261212.md (fixture
wording section); they become binding at preregistration freeze.
Completion predicates operate on the job's recorded result_items /
turn_status as stored by the controller (store rows), never on live LLM
output directly.
"""
import json

# Verbatim prompt texts (open-points doc, fixture table).
FX_A_PROMPT = "In the shell, run: echo FXA-SHELL-OUT\nThen reply with exactly: FXA-DONE"
FX_B_PROMPT = ("In the shell, first run: echo FXB-STARTED\n"
               "Then run: sleep 120\n"
               "Then reply with exactly: FXB-DONE")
FX_C_PROMPT = ("Reply with exactly: FXC-FIRST\n"
               "Then, in the shell, run: sleep 60\n"
               "Then reply with exactly: FXC-DONE")
# FX-D reuses the FX-A prompt verbatim; the fault is in the launch config
# (-c model="nonexistent-model-zzz-20261211", established in PR section 3.2).
FX_D_PROMPT = FX_A_PROMPT
FX_D_MODEL_OVERRIDE = 'nonexistent-model-zzz-20261211'

FIXTURES = {
    "FX-A": {"prompt": FX_A_PROMPT, "expected_sec": 60},
    "FX-B": {"prompt": FX_B_PROMPT, "expected_sec": 180},
    "FX-C": {"prompt": FX_C_PROMPT, "expected_sec": 120},
    "FX-D": {"prompt": FX_D_PROMPT, "expected_sec": 60},
}


def _items(job):
    raw = job.get("result_items") if job else None
    if not raw:
        return []
    if isinstance(raw, str):
        try:
            return json.loads(raw)
        except Exception:
            return []
    return raw


def _agent_messages(job):
    return [it.get("text") or "" for it in _items(job)
            if it.get("type") == "agentMessage"]


def _all_item_text(job):
    out = []
    for it in _items(job):
        for key in ("text", "output", "aggregatedOutput"):
            v = it.get(key)
            if isinstance(v, str):
                out.append(v)
    return "\n".join(out)


def check_completion(fixture_id, job):
    """Return (ok, detail). Primary predicate per the open-points doc;
    the shell-output check is secondary evidence, reported but not
    conflated with the primary predicate."""
    if not job:
        return False, "no job row"
    msgs = _agent_messages(job)
    if fixture_id == "FX-A":
        ok = any("FXA-DONE" in m for m in msgs)
        shell = "FXA-SHELL-OUT" in _all_item_text(job)
        return ok, {"primary_agent_message": ok, "secondary_shell_output": shell}
    if fixture_id == "FX-B":
        ok = any("FXB-DONE" in m for m in msgs)
        shell = "FXB-STARTED" in _all_item_text(job)
        return ok, {"primary_agent_message": ok, "secondary_shell_output": shell}
    if fixture_id == "FX-C":
        first = next((i for i, m in enumerate(msgs) if "FXC-FIRST" in m), None)
        last = next((i for i, m in enumerate(msgs) if "FXC-DONE" in m), None)
        ok = first is not None and last is not None and first < last
        return ok, {"first_idx": first, "done_idx": last}
    if fixture_id == "FX-D":
        err = job.get("error_info")
        if isinstance(err, str):
            try:
                err = json.loads(err)
            except Exception:
                err = None
        code = (err or {}).get("codexErrorInfo")
        ok = job.get("turn_status") == "failed" and code == "modelNotFound"
        return ok, {"turn_status": job.get("turn_status"), "codexErrorInfo": code}
    raise ValueError(f"unknown fixture {fixture_id}")


# --- deterministic markers for C-F11 (W4) ---
# Layer (i): the fixture's first shell step is `echo FXB-STARTED`, the
# second is `sleep 120`. The harness detects "sleep has started" without
# operator judgement via either of two mechanical signals:
#   1. process-table signal: a `sleep 120` process exists in the
#      app-server's process tree (primary; no shim required);
#   2. shim tap signal: the pass-through shim log records the
#      commandExecution item carrying FXB-STARTED (when the shim is in
#      the path anyway).
# Layer (ii): first agentMessage (FXC-FIRST) observed in the shim tap log
# or, once recorded, in the store's result stream.
MARKERS = {
    "C-F11-i": {"kind": "sleep_process", "argv": ["sleep", "120"],
                "tap_substring": "FXB-STARTED"},
    "C-F11-ii": {"kind": "agent_message", "substring": "FXC-FIRST",
                 "sleep_argv": ["sleep", "60"]},
}

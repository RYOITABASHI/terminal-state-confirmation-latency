"""Version identification for the experiment-C subject and harness.

The preregistration draft (section 5.2) requires the subject version to
be pinned by git commit + per-file SHA-256 at freeze time. This module
computes that manifest; the trial runner writes it into every run dir
(version.json) before the first trial starts.

Two subject variants exist:
  - "production": the unmodified ACL at the recorded agent-control commit.
  - "periodic-reconcile" (W6, the C-F5 (b) variant): the production
    Controller plus a steady-state periodic reconcile loop, implemented
    as a subclass inside this harness (variant_periodic.py). The delta is
    limited to ADDING periodic reconcile invocations; no production file
    is modified.
"""
import hashlib, json, os, subprocess

from topology import AGENT_CONTROL, EXP_C_DIR

ACL_FILES = ["acl/controller.py", "acl/supervisor.py", "acl/daemon.py",
             "acl/receiver.py", "acl/receiver_daemon.py", "acl/store.py",
             "acl/appserver.py"]
HARNESS_FILES = ["topology.py", "controller_runner.py", "supervisor_runner.py",
                 "variant_periodic.py", "shim_process.py", "shim_launcher.py",
                 "proxy.py", "injectors.py", "fixtures.py", "cells.py",
                 "metrics.py", "scheduler.py", "trial_runner.py", "teardown.py"]

PERIODIC_RECONCILE_VARIANT_ID = "exp-c/periodic-reconcile/v1"
DEFAULT_RECONCILE_PERIOD_SEC = 300  # design value P (preregistration draft 5.1)


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _git_head(repo):
    try:
        out = subprocess.run(["git", "-C", repo, "rev-parse", "HEAD"],
                             capture_output=True, text=True, timeout=10)
        return out.stdout.strip() or None
    except Exception:
        return None


def subject_manifest(variant="production", reconcile_period_sec=None):
    acl_hashes = {rel: _sha256(os.path.join(AGENT_CONTROL, rel)) for rel in ACL_FILES}
    harness_hashes = {rel: _sha256(os.path.join(EXP_C_DIR, rel))
                      for rel in HARNESS_FILES
                      if os.path.exists(os.path.join(EXP_C_DIR, rel))}
    manifest = {
        "subject_variant": variant,
        "agent_control_git_head": _git_head(AGENT_CONTROL),
        "acl_file_sha256": acl_hashes,
        "harness_file_sha256": harness_hashes,
    }
    if variant == "periodic-reconcile":
        manifest["variant_id"] = PERIODIC_RECONCILE_VARIANT_ID
        manifest["reconcile_period_sec"] = reconcile_period_sec or DEFAULT_RECONCILE_PERIOD_SEC
        manifest["variant_delta"] = (
            "Adds a steady-state periodic Controller.reconcile() invocation "
            f"every {manifest['reconcile_period_sec']}s to the unmodified "
            "production Controller (subclass in drills/exp-c/variant_periodic.py). "
            "No production file is modified. Pre-fix inspection finding "
            "(reconcile fires only at controller start and on adapter death) "
            "is recorded as design history, not as an experiment result.")
    return manifest


def write_manifest(layout, variant="production", reconcile_period_sec=None):
    manifest = subject_manifest(variant, reconcile_period_sec)
    with open(layout.version_file, "w") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1, sort_keys=True)
    return manifest

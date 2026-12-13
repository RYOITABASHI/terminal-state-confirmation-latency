import json, os, tempfile, unittest

import tests  # noqa: F401  (path setup)
from topology import RunLayout, IsolationError, PRODUCTION_BACKOFF
from version import subject_manifest


class TestTopology(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def test_production_state_dir_rejected(self):
        with self.assertRaises(IsolationError):
            RunLayout(os.path.expanduser("~/.local/state/agent-control/x"))

    def test_agent_control_dir_rejected(self):
        with self.assertRaises(IsolationError):
            RunLayout(os.path.expanduser("[MASKED]"))

    def test_experiment_b_dir_rejected(self):
        with self.assertRaises(IsolationError):
            RunLayout(os.path.join(self.tmp, "experiment-b-main-run"))

    def test_build_writes_production_parameters(self):
        layout = RunLayout(os.path.join(self.tmp, "run1")).build()
        cfg = json.load(open(layout.config))
        self.assertEqual(cfg["delivery_backoff"], PRODUCTION_BACKOFF)
        self.assertEqual(cfg["delivery_backoff"], [30, 120, 600, 600])
        self.assertEqual(cfg["approval_dwell_sec"], 300)
        # safe_state_path must be run-local, never the production one
        self.assertTrue(cfg["safe_state_path"].startswith(layout.run_dir))
        for name in ("ensure_controller.sh", "ensure_receiver.sh"):
            path = os.path.join(layout.bin_dir, name)
            self.assertTrue(os.path.exists(path))
            body = open(path).read()
            self.assertIn(layout.run_dir, body)
            self.assertNotIn(os.path.expanduser("~/.local/state"), body)

    def test_fxd_profile_adds_model_override(self):
        layout = RunLayout(os.path.join(self.tmp, "run2")).build(
            config_profile="fxd-model-not-found")
        cfg = json.load(open(layout.config))
        self.assertIn("nonexistent-model-zzz-20261211",
                      json.dumps(cfg["extra_codex_args"]))

    def test_periodic_profile_uses_variant_runner(self):
        layout = RunLayout(os.path.join(self.tmp, "run3")).build(
            config_profile="periodic-reconcile", reconcile_period_sec=300,
            use_shim=True)
        body = open(os.path.join(layout.bin_dir, "ensure_controller.sh")).read()
        self.assertIn("controller_runner.py", body)
        self.assertIn("--variant", body)
        self.assertIn("periodic-reconcile", body)
        self.assertIn("--shim-control-sock", body)

    def test_supervisor_targets_run_local(self):
        layout = RunLayout(os.path.join(self.tmp, "run4")).build()
        for t in layout.supervisor_targets():
            self.assertTrue(t["status"].startswith(layout.run_dir))
            self.assertTrue(t["ensure"].startswith(layout.run_dir))

    def test_version_manifest(self):
        m = subject_manifest("periodic-reconcile", 300)
        self.assertEqual(m["subject_variant"], "periodic-reconcile")
        self.assertEqual(m["reconcile_period_sec"], 300)
        self.assertTrue(m["agent_control_git_head"])
        self.assertEqual(len(m["acl_file_sha256"]["acl/controller.py"]), 64)
        self.assertIn("variant_delta", m)


if __name__ == "__main__":
    unittest.main()

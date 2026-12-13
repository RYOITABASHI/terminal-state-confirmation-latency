"""RolloutReader terminal-status mapping (regression tests for the
W8 C-F10 probe finding, 2026-12-12): a failed turn ends in a
task_complete event whose payload carries an error; it must be read
as "failed", not "completed"."""
import json, os, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from trial_runner import RolloutReader


def _write_rollout(root, thread_id, payloads):
    path = os.path.join(root, f"rollout-2026-12-12T00-00-00-{thread_id}.jsonl")
    with open(path, "w") as f:
        for p in payloads:
            f.write(json.dumps({"payload": p}) + "\n")
    return path


class TestRolloutReader(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.reader = RolloutReader(sessions_root=self.tmp)

    def test_completed(self):
        tid = "thread-ok"
        _write_rollout(self.tmp, tid, [
            {"type": "task_complete", "turn_id": "t1",
             "last_agent_message": "done", "error": None}])
        self.assertEqual(self.reader.terminal_status(tid, "t1"), "completed")

    def test_failed_via_error_payload(self):
        tid = "thread-failed"
        _write_rollout(self.tmp, tid, [
            {"type": "task_complete", "turn_id": "t1",
             "last_agent_message": None,
             "error": {"message": "model not supported",
                       "codex_error_info": "modelNotFound"}}])
        self.assertEqual(self.reader.terminal_status(tid, "t1"), "failed")

    def test_interrupted(self):
        tid = "thread-aborted"
        _write_rollout(self.tmp, tid, [
            {"type": "turn_aborted", "turn_id": "t1"}])
        self.assertEqual(self.reader.terminal_status(tid, "t1"), "interrupted")

    def test_missing_thread(self):
        self.assertIsNone(self.reader.terminal_status("no-such-thread", "t1"))


if __name__ == "__main__":
    unittest.main()

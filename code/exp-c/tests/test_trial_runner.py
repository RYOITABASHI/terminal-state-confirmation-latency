import os, tempfile, unittest

import tests  # noqa: F401
from injectors import InjectContext
from scheduler import TrialLedger
from trial_runner import TrialRunner
from tests.test_injectors import FakeClock, FakeProcs


class World:
    """Scripted job lifecycle shared by the fake stack and fake store."""

    def __init__(self, mode):
        self.mode = mode
        self.step = 0
        self.procs = FakeProcs()
        self.job_dict = None

    def submit(self):
        turn = "turn-1" if self.mode == "f1a_blocked" else None
        self.job_dict = {"job_id": "job-1", "state": "dispatched",
                         "turn_id": turn, "created_at": 1000.0,
                         "completed_at": None, "acknowledged_at": None,
                         "turn_status": None, "result_items": "[]",
                         "error_info": None}
        return "job-1"

    def job(self, job_id):
        self.step += 1
        j = dict(self.job_dict)
        if self.mode == "f1a_blocked":
            return j
        if self.step >= 2:
            j["state"] = "running"
            j["turn_id"] = "turn-1"
        killed = len(self.procs.signals) > 0
        if self.mode == "normal" and self.step >= 4:
            j.update(state="completed", turn_status="completed",
                     completed_at=1000.0 + self.step, acknowledged_at=1002.0 + self.step)
        if self.mode == "kill_recovers" and killed and self.step >= 6:
            j.update(state="completed", turn_status="completed",
                     completed_at=1000.0 + self.step, acknowledged_at=1002.0 + self.step)
        if self.mode == "never_recovers" and killed:
            j["state"] = "running"  # stuck forever
        return j


class FakeStore:
    def __init__(self, world):
        self.world = world

    def job(self, job_id):
        return self.world.job(job_id)


class FakeStack:
    def __init__(self, spec, world, teardown_report=None):
        self.spec = spec
        self.world = world
        self.layout = None
        self._teardown = teardown_report or {"clean": True, "residue": []}

    def start(self):
        pass

    def submit(self, prompt, idempotency_key=None):
        return self.world.submit()

    def ctl(self, req):
        return {"ok": True}

    def ctx(self):
        clock = self.world_clock
        return InjectContext(
            layout=type("L", (), {"receiver_sock": "/tmp/x", "shim_sock": "/tmp/y",
                                  "proxy_sock": "/tmp/z"})(),
            ctl_fn=self.ctl, store=FakeStore(self.world), procs=self.world.procs,
            receiver_control_fn=lambda cmd, **k: b'{"type":"ok"}',
            shim_control_fn=lambda cmd, **k: {"ok": True},
            proxy_control_fn=lambda cmd, **k: {"ok": True},
            clock=clock.time, sleep=clock.sleep)

    def job(self, job_id):
        return self.world.job(job_id)

    def receiver_info(self, job_id):
        return {"saved": True, "processed_count": 1, "duplicate_deliveries": 0,
                "duplicate_job_rows": 0, "duplicate_executions": 0,
                "send_attempts": 1}

    def real_terminal(self, job_id):
        j = self.world.job_dict
        return "completed" if j and j.get("state") == "completed" else None

    def notification_written(self, job_id):
        return True

    def natural_restart_detected(self):
        return False

    def teardown(self):
        return self._teardown


def make_runner(world, teardown_report=None):
    ledger = TrialLedger(os.path.join(tempfile.mkdtemp(), "ledger.jsonl"))
    clock = FakeClock()

    def factory(spec):
        stack = FakeStack(spec, world, teardown_report)
        stack.world_clock = clock
        return stack

    runner = TrialRunner(factory, ledger, clock=clock.time, sleep=clock.sleep,
                         poll_interval=1.0)
    return runner, ledger


def spec(cell_id, kind="fault", wave=1):
    from cells import CELL_BY_ID
    cell = CELL_BY_ID[cell_id] if kind == "fault" else None
    return {"trial_id": f"{cell_id}-w{wave}", "wave": wave, "kind": kind,
            "cell_id": cell_id, "control_group": None,
            "fixture": cell.fixture if cell else "FX-A",
            "config_profile": "default", "needs_shim": None,
            "m8_sec": cell.m8_sec if cell else None, "anchor": "t_inject",
            "is_retry": False}


class TestTrialRunner(unittest.TestCase):
    def test_control_completes(self):
        world = World("normal")
        runner, ledger = make_runner(world)
        s = spec("CTRL", kind="control")
        s["trial_id"] = "CTRL-FXA-w1"
        s["control_group"] = "CTRL-FXA"
        rec = runner.run_trial(s)
        self.assertEqual(rec["classification"], "control_completed")
        self.assertEqual(len(ledger.records()), 1)

    def test_f2_kill_recovers(self):
        world = World("kill_recovers")
        runner, _ = make_runner(world)
        rec = runner.run_trial(spec("C-F2"))
        self.assertEqual(rec["classification"], "recovered")
        self.assertEqual(rec["metrics"]["M1"], 1)
        self.assertTrue(world.procs.signals)  # the appserver was really "killed"

    def test_never_recovers_is_recovery_failed(self):
        world = World("never_recovers")
        runner, _ = make_runner(world)
        rec = runner.run_trial(spec("C-F2"))
        self.assertEqual(rec["classification"], "recovery_failed")
        self.assertEqual(rec["metrics"]["M1"], 0)

    def test_injection_not_established(self):
        world = World("f1a_blocked")
        runner, _ = make_runner(world)
        rec = runner.run_trial(spec("C-F1-a"))
        self.assertEqual(rec["classification"], "injection_not_established")

    def test_teardown_residue_reclassifies_measurement_fault(self):
        world = World("kill_recovers")
        runner, _ = make_runner(world, teardown_report={"clean": False,
                                                         "residue": [4242]})
        rec = runner.run_trial(spec("C-F2"))
        self.assertEqual(rec["classification"], "measurement_fault")
        self.assertEqual(rec["teardown_residue"], [4242])


if __name__ == "__main__":
    unittest.main()

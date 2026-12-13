import signal, unittest

import tests  # noqa: F401
import injectors


class FakeClock:
    def __init__(self):
        self.t = 1000.0

    def time(self):
        return self.t

    def sleep(self, sec):
        self.t += sec


class FakeStore:
    def __init__(self, job_seq):
        # job_seq: callable(call_count) -> job dict or None
        self.job_seq = job_seq
        self.calls = 0

    def job(self, job_id):
        self.calls += 1
        return self.job_seq(self.calls)


class FakeProcs:
    def __init__(self, pids=None, processes=None):
        self.pids = pids or {"controller": 111, "receiver": 222,
                             "supervisor": 333, "appserver": 444}
        self.signals = []
        self.processes = processes or []

    def pid_of(self, layout, role):
        return self.pids.get(role)

    def signal(self, pid, sig):
        self.signals.append((pid, sig))

    def alive(self, pid):
        return True

    def find_processes(self, argv):
        return list(self.processes)


class FakeLayout:
    run_dir = "/tmp/exp-c-test"
    receiver_sock = "/tmp/exp-c-test/receiver.sock"
    shim_sock = "/tmp/exp-c-test/shim.sock"
    proxy_sock = "/tmp/exp-c-test/proxy.sock"


def make_ctx(store, procs=None, **over):
    clock = FakeClock()
    kw = dict(layout=FakeLayout(), ctl_fn=lambda req: {"ok": True},
              store=store, procs=procs or FakeProcs(),
              receiver_control_fn=lambda cmd, **k: b'{"type":"ok"}',
              shim_control_fn=lambda cmd, **k: {"ok": True},
              proxy_control_fn=lambda cmd, **k: {"ok": True, "armed_until": 1},
              clock=clock.time, sleep=clock.sleep)
    kw.update(over)
    return injectors.InjectContext(**kw)


RUNNING = {"state": "running", "turn_id": "turn-1", "completed_at": None,
           "acknowledged_at": None}


class TestInjectors(unittest.TestCase):
    def test_f1a_kills_before_turn_id(self):
        store = FakeStore(lambda n: {"state": "dispatched", "turn_id": None})
        procs = FakeProcs()
        rec = injectors.inj_f1(make_ctx(store, procs), "job1", "C-F1-a")
        self.assertTrue(rec["established"])
        self.assertEqual(procs.signals, [(111, signal.SIGKILL)])
        self.assertFalse(rec["evidence"]["turn_id_recorded_at_kill"])

    def test_f1a_fails_if_turn_id_already_recorded(self):
        store = FakeStore(lambda n: dict(RUNNING))
        procs = FakeProcs()
        rec = injectors.inj_f1(make_ctx(store, procs), "job1", "C-F1-a")
        self.assertFalse(rec["established"])
        self.assertEqual(procs.signals, [])

    def test_f1b_waits_for_turn_id(self):
        seq = [{"state": "dispatched", "turn_id": None},
               {"state": "running", "turn_id": "turn-9"}]
        store = FakeStore(lambda n: seq[min(n - 1, 1)])
        procs = FakeProcs()
        rec = injectors.inj_f1(make_ctx(store, procs), "job1", "C-F1-b")
        self.assertTrue(rec["established"])
        self.assertTrue(rec["evidence"]["turn_id_recorded_at_kill"])

    def test_f3_barrier_kills_all_but_supervisor(self):
        done = {"state": "completed", "turn_id": "t", "completed_at": 1050.0,
                "acknowledged_at": None}
        store = FakeStore(lambda n: done)
        procs = FakeProcs()
        rec = injectors.inj_f3(make_ctx(store, procs), "job1")
        self.assertTrue(rec["established"])
        killed = {pid for pid, _ in procs.signals}
        self.assertEqual(killed, {111, 222, 444})
        self.assertIsNone(rec["evidence"]["acknowledged_at_at_kill"])

    def test_f3_race_lost_when_already_acked(self):
        acked = {"state": "completed", "turn_id": "t", "completed_at": 1050.0,
                 "acknowledged_at": 1051.0}
        store = FakeStore(lambda n: acked)
        procs = FakeProcs()
        rec = injectors.inj_f3(make_ctx(store, procs), "job1")
        self.assertFalse(rec["established"])
        self.assertEqual(procs.signals, [])

    def test_f4ii_kills_supervisor_then_controller(self):
        store = FakeStore(lambda n: dict(RUNNING))
        procs = FakeProcs()
        rec = injectors.inj_f4(make_ctx(store, procs), "job1", "C-F4-ii")
        self.assertTrue(rec["established"])
        self.assertEqual(procs.signals,
                         [(333, signal.SIGKILL), (111, signal.SIGKILL)])

    def test_f16_sends_sigstop(self):
        store = FakeStore(lambda n: dict(RUNNING))
        procs = FakeProcs()
        rec = injectors.inj_f16(make_ctx(store, procs), "job1")
        self.assertTrue(rec["established"])
        self.assertEqual(procs.signals, [(111, signal.SIGSTOP)])

    def test_ack_loss_and_delay_params(self):
        seen = {}

        def recv_ctl(cmd, **kw):
            seen.update(cmd=cmd, **kw)
            return b'{"type":"ok"}'
        ctx = make_ctx(FakeStore(lambda n: dict(RUNNING)),
                       receiver_control_fn=recv_ctl)
        rec = injectors.inj_ack_loss(ctx, "job1", "C-F15", 3)
        self.assertTrue(rec["established"])
        self.assertEqual(seen, {"cmd": "drop_next_ack", "n": 3})
        seen.clear()
        rec = injectors.inj_ack_delay(ctx, "job1", "C-F7-long", 180)
        self.assertEqual(seen, {"cmd": "set_delay_ack", "sec": 180})
        self.assertTrue(rec["established"])

    def test_f12_arms_only_after_running(self):
        store = FakeStore(lambda n: dict(RUNNING))
        rec = injectors.inj_f12(make_ctx(store), "job1")
        self.assertTrue(rec["established"])
        self.assertEqual(rec["params"]["duration_sec"], 120)
        store2 = FakeStore(lambda n: {"state": "queued", "turn_id": None})
        clock = FakeClock()
        ctx = make_ctx(store2, clock=clock.time, sleep=clock.sleep)
        rec2 = injectors.inj_f12(ctx, "job1")
        self.assertFalse(rec2["established"])

    def test_f11_marker_via_sleep_process(self):
        store = FakeStore(lambda n: dict(RUNNING))
        procs = FakeProcs(processes=[999])
        rec = injectors.inj_f11(make_ctx(store, procs), "job1", "C-F11-i")
        self.assertTrue(rec["established"])
        self.assertEqual(rec["evidence"]["firing_state"], "fired")

    def test_f11_unfireable_when_already_terminal(self):
        store = FakeStore(lambda n: {"state": "completed", "turn_id": "t"})
        rec = injectors.inj_f11(make_ctx(store), "job1", "C-F11-i")
        self.assertFalse(rec["established"])
        self.assertEqual(rec["evidence"]["firing_state"],
                         "unfireable_already_complete")

    def test_f10_config_type_record(self):
        rec = injectors.inj_f10(make_ctx(FakeStore(lambda n: None)), None)
        self.assertTrue(rec["established"])
        self.assertIsNone(rec["t_inject"])
        self.assertEqual(rec["anchor"], "T1")

    def test_shim_faults_arm_and_mark_log_source(self):
        seen = {}

        def shim_ctl(cmd, **kw):
            seen.update(cmd=cmd, **kw)
            return {"ok": True}
        ctx = make_ctx(FakeStore(lambda n: dict(RUNNING)), shim_control_fn=shim_ctl)
        rec = injectors.inj_f5(ctx, "job1")
        self.assertEqual(seen["cmd"], "drop_next")
        self.assertEqual(rec["t_inject_source"], "shim_log")
        rec = injectors.inj_f9(ctx, "job1")
        self.assertEqual(seen["cmd"], "hold_until")
        self.assertEqual(seen["release_method"], "turn/completed")


if __name__ == "__main__":
    unittest.main()

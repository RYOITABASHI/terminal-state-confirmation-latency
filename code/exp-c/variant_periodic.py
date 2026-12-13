"""W6: the C-F5 (b) subject variant - production Controller + steady-state
periodic reconcile.

Implemented as a subclass of the unmodified acl.controller.Controller.
The ONLY behavioral delta is a daemon thread that calls reconcile()
every P seconds while run() is active (the production loop calls
reconcile() at startup and on adapter death only - the inspection
finding behind C-F5). reconcile() itself is the production code path:
for an in-flight job whose turn silently completed, thread/read returns
the terminal turn and _finalize_turn closes it, which is exactly the
detection mechanism C-F5 measures on the fixed variant.

Standing cost: every periodic cycle appends one JSON line to the cycle
log (if configured) so the reconcile load can be reported alongside
experiment B's B3 standing cost (redesign plan section 2, ground (3)).
"""
import json, os, threading, time

from acl.controller import Controller


class PeriodicReconcileController(Controller):
    VARIANT_ID = "exp-c/periodic-reconcile/v1"

    def __init__(self, store, receiver_sock, config=None,
                 reconcile_period_sec=300, cycle_log_path=None):
        super().__init__(store, receiver_sock, config)
        self.reconcile_period_sec = reconcile_period_sec
        self.cycle_log_path = cycle_log_path
        self._periodic_stop = threading.Event()
        self._periodic_thread = None
        self.periodic_cycles = 0

    def _log_cycle(self, note):
        self.periodic_cycles += 1
        if self.cycle_log_path:
            try:
                with open(self.cycle_log_path, "a") as f:
                    f.write(json.dumps({
                        "at": time.time(), "cycle": self.periodic_cycles,
                        "period_sec": self.reconcile_period_sec,
                        "variant": self.VARIANT_ID, "note": note}) + "\n")
            except Exception:
                pass

    def _periodic_loop(self):
        while not self._periodic_stop.wait(self.reconcile_period_sec):
            try:
                self.reconcile()
                self._log_cycle("reconcile")
            except Exception as e:  # never let the variant thread kill the run
                self._log_cycle(f"error: {e}")

    def run(self):
        self._periodic_thread = threading.Thread(target=self._periodic_loop,
                                                 daemon=True)
        self._periodic_thread.start()
        try:
            super().run()
        finally:
            self._periodic_stop.set()

    def stop(self):
        self._periodic_stop.set()
        super().stop()

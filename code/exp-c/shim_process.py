#!/usr/bin/env python3
"""W2: notification relay shim process.

Sits on the stdio path between the Controller's adapter and the real
codex app-server:  controller <-> [this process] <-> codex app-server.
It is a separate OS process; the Controller code is unmodified (the
harness redirects the adapter's codex binary path to shim_launcher.py,
which execs this program).

Relay semantics: JSONL lines are forwarded verbatim in both directions,
except for operations armed through the control socket:

  drop_next       {method}  - drop the next server->client notification
                              whose method matches (C-F5: turn/completed)
  duplicate_next  {method}  - forward the next matching notification twice
                              (C-F8)
  hold_until      {methods, release_method} - buffer notifications whose
                              method is in `methods`; when a notification
                              with `release_method` has been forwarded,
                              flush the buffer AFTER it (C-F9's single
                              fixed permutation: a preceding item/completed
                              is released after turn/completed)
  release                   - flush any held buffer immediately
  status                    - report armed ops and counters

Every event (forwarded / dropped / duplicated / held / released) is
appended to the shim log as one JSON line with timestamp, direction,
method, JSON-RPC id (when present) and action - the independent
injection record required by redesign plan 5.3 (GPT condition: shim
injections are recorded independently, before/after, with ids, times
and counts). Pass-through mode = no ops armed; the log still records
every event, which is what makes the pass-through control trials able
to prove the shim changed nothing but observation.
"""
import json, os, socket, subprocess, sys, threading, time


class Shim:
    def __init__(self, real_codex, codex_args, control_sock, log_path):
        self.real_codex = real_codex
        self.codex_args = codex_args
        self.control_sock = control_sock
        self.log_path = log_path
        self.lock = threading.Lock()
        self.armed_drop = []        # list of methods, one-shot each
        self.armed_dup = []
        self.hold = None            # {"methods": set, "release_method": str, "buffer": [lines]}
        self.counters = {"forwarded": 0, "dropped": 0, "duplicated": 0,
                         "held": 0, "released": 0}
        self.proc = None
        self._log_lock = threading.Lock()

    # ---------- logging ----------
    def log(self, direction, obj, action):
        rec = {"at": time.time(), "dir": direction, "action": action,
               "method": obj.get("method") if isinstance(obj, dict) else None,
               "id": obj.get("id") if isinstance(obj, dict) else None}
        with self._log_lock:
            with open(self.log_path, "a") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    # ---------- control ----------
    def handle_control(self, req):
        cmd = req.get("cmd")
        with self.lock:
            if cmd == "drop_next":
                self.armed_drop.append(req["method"])
                return {"ok": True, "armed_drop": list(self.armed_drop)}
            if cmd == "duplicate_next":
                self.armed_dup.append(req["method"])
                return {"ok": True, "armed_dup": list(self.armed_dup)}
            if cmd == "hold_until":
                self.hold = {"methods": set(req["methods"]),
                             "release_method": req["release_method"],
                             "buffer": []}
                return {"ok": True}
            if cmd == "release":
                buf = self.hold["buffer"] if self.hold else []
                if self.hold:
                    self.hold["buffer"] = []
                return {"ok": True, "released": len(buf), "_flush": buf}
            if cmd == "status":
                return {"ok": True, "counters": dict(self.counters),
                        "armed_drop": list(self.armed_drop),
                        "armed_dup": list(self.armed_dup),
                        "holding": bool(self.hold),
                        "held_buffer": len(self.hold["buffer"]) if self.hold else 0}
        return {"ok": False, "error": f"unknown cmd {cmd}"}

    def serve_control(self):
        if os.path.exists(self.control_sock):
            os.unlink(self.control_sock)
        srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        srv.bind(self.control_sock)
        srv.listen(8)
        while True:
            try:
                conn, _ = srv.accept()
            except OSError:
                return
            threading.Thread(target=self._control_conn, args=(conn,),
                             daemon=True).start()

    def _control_conn(self, conn):
        try:
            conn.settimeout(10)
            buf = b""
            while b"\n" not in buf:
                chunk = conn.recv(65536)
                if not chunk:
                    return
                buf += chunk
            req = json.loads(buf.decode().splitlines()[0])
            resp = self.handle_control(req)
            flush = resp.pop("_flush", None)
            conn.sendall((json.dumps(resp) + "\n").encode())
            if flush:
                for line in flush:
                    self._emit_to_client(line, "released")
        except Exception:
            pass
        finally:
            try:
                conn.close()
            except Exception:
                pass

    # ---------- relay ----------
    def _emit_to_client(self, line, action, obj=None):
        sys.stdout.write(line + "\n")
        sys.stdout.flush()
        with self.lock:
            if action == "released":
                self.counters["released"] += 1
            else:
                self.counters["forwarded"] += 1
        self.log("s2c", obj if obj is not None else _try_parse(line), action)

    def pump_client_to_server(self):
        for line in sys.stdin:
            line = line.rstrip("\n")
            if not line:
                continue
            self.log("c2s", _try_parse(line), "forwarded")
            self.proc.stdin.write(line + "\n")
            self.proc.stdin.flush()
        try:
            self.proc.stdin.close()
        except Exception:
            pass

    def pump_server_to_client(self):
        for line in self.proc.stdout:
            line = line.rstrip("\n")
            if not line:
                continue
            obj = _try_parse(line)
            method = obj.get("method") if isinstance(obj, dict) else None
            is_notification = isinstance(obj, dict) and "method" in obj and "id" not in obj
            with self.lock:
                if is_notification and method in self.armed_drop:
                    self.armed_drop.remove(method)
                    self.counters["dropped"] += 1
                    self.log("s2c", obj, "dropped")
                    continue
                dup = False
                if is_notification and method in self.armed_dup:
                    self.armed_dup.remove(method)
                    dup = True
                if self.hold and is_notification and method in self.hold["methods"]:
                    self.hold["buffer"].append(line)
                    self.counters["held"] += 1
                    self.log("s2c", obj, "held")
                    continue
                release_buffer = None
                if self.hold and is_notification and method == self.hold["release_method"]:
                    release_buffer = self.hold["buffer"]
                    self.hold["buffer"] = []
                    self.hold = None
            self._emit_to_client(line, "forwarded", obj)
            if dup:
                with self.lock:
                    self.counters["duplicated"] += 1
                self._emit_to_client(line, "duplicated", obj)
            if release_buffer:
                for held in release_buffer:
                    self._emit_to_client(held, "released")

    def run(self):
        self.proc = subprocess.Popen(
            [self.real_codex] + self.codex_args,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, bufsize=1)
        threading.Thread(target=self.serve_control, daemon=True).start()
        threading.Thread(target=self.pump_client_to_server, daemon=True).start()
        # stderr of the child is drained and discarded (as in AppServer).
        threading.Thread(target=lambda: [None for _ in self.proc.stderr],
                         daemon=True).start()
        self.pump_server_to_client()
        return self.proc.wait()


def _try_parse(line):
    try:
        return json.loads(line)
    except Exception:
        return None


def main():
    real_codex = os.environ["EXP_C_REAL_CODEX"]
    control_sock = os.environ["EXP_C_SHIM_CONTROL_SOCK"]
    log_path = os.environ.get("EXP_C_SHIM_LOG") or os.devnull
    shim = Shim(real_codex, sys.argv[1:], control_sock, log_path)
    sys.exit(shim.run())


if __name__ == "__main__":
    main()

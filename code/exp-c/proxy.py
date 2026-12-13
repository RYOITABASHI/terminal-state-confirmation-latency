#!/usr/bin/env python3
"""W5: C-F12 upstream disruption proxy.

An isolated HTTP forward proxy (CONNECT tunneling) placed in front of
the app-server's upstream API path via the HTTPS_PROXY environment of
the controller process. Behavior:

  - Default: tunnel everything transparently.
  - Armed (control socket, {cmd: arm, duration_sec}): for the armed
    window, TCP connections whose CONNECT target host matches the
    upstream host list are refused/reset immediately. All other hosts
    keep tunneling. The trial runner arms the proxy ONLY after the
    job's task_started (per the redefined C-F12), so MCP startup and
    job submission paths are never inside the window.
  - Every connection attempt is appended to the proxy log (JSONL):
    time, target host, action (tunneled / disrupted), window state -
    the independent injection record for C-F12.

The proxy never inspects or alters payload bytes; disruption is purely
at connection establishment, mirroring the observed upstream failure
(responseStreamDisconnected).
"""
import base64, json, os, select, socket, sys, threading, time
from urllib.parse import urlparse


def _chain_proxy_from_env():
    """The sandbox's own egress proxy, if any. This VM's direct egress
    is not equivalent to the production path: codex normally reaches
    the upstream THROUGH the runtime egress proxy (HTTPS_PROXY env),
    and direct connections get their streams reset (W8 stage-4 first
    attempt, 2026-12-12: repeated responseStreamDisconnected). The
    disruption proxy therefore chains its upstream leg through the
    egress proxy when one is configured (EXP_C_CHAIN_PROXY, else the
    proxy process's own HTTPS_PROXY at startup), so the only new
    element in the path is this proxy itself."""
    raw = os.environ.get("EXP_C_CHAIN_PROXY") or os.environ.get("HTTPS_PROXY")
    if not raw:
        return None
    u = urlparse(raw)
    if not u.hostname or not u.port:
        return None
    auth = None
    if u.username:
        cred = f"{u.username}:{u.password or ''}"
        auth = base64.b64encode(cred.encode()).decode()
    return {"host": u.hostname, "port": u.port, "auth": auth}


# The upstream host set must match the backend actually in use. With a
# ChatGPT-account backend the app-server's model traffic goes to
# chatgpt.com (empirically confirmed by the W8 stage-4 connectivity
# check, 2026-12-12: 54 tunneled CONNECTs to chatgpt.com in one FX-A
# turn, none to api.openai.com). api.openai.com stays in the list for
# API-key backends.
DEFAULT_UPSTREAM_HOSTS = ("chatgpt.com", "api.openai.com", "openai.com")


class DisruptionProxy:
    def __init__(self, listen_port, control_sock, log_path,
                 upstream_hosts=DEFAULT_UPSTREAM_HOSTS, chain_proxy=None):
        self.listen_port = listen_port
        self.control_sock = control_sock
        self.log_path = log_path
        self.upstream_hosts = tuple(upstream_hosts)
        # None = direct upstream connections. The CLI entrypoint passes
        # _chain_proxy_from_env() explicitly; unit tests construct the
        # proxy directly and must stay hermetic (no ambient env chain).
        self.chain_proxy = chain_proxy
        self.lock = threading.Lock()
        self.armed_until = 0.0
        self.armed_total_sec = 0.0
        self.running = False
        self._log_lock = threading.Lock()

    # ---------- state ----------
    def is_armed(self, now=None):
        with self.lock:
            return (now or time.time()) < self.armed_until

    def arm(self, duration_sec, now=None):
        now = now or time.time()
        with self.lock:
            self.armed_until = now + duration_sec
            self.armed_total_sec = duration_sec
        self.log({"at": now, "event": "arm", "duration_sec": duration_sec})
        return {"ok": True, "armed_until": self.armed_until}

    def disarm(self):
        with self.lock:
            self.armed_until = 0.0
        self.log({"at": time.time(), "event": "disarm"})
        return {"ok": True}

    def status(self):
        return {"ok": True, "armed": self.is_armed(),
                "armed_until": self.armed_until}

    def is_upstream(self, host):
        return any(host == h or host.endswith("." + h) for h in self.upstream_hosts)

    def log(self, rec):
        with self._log_lock:
            with open(self.log_path, "a") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    # ---------- control ----------
    def serve_control(self):
        if os.path.exists(self.control_sock):
            os.unlink(self.control_sock)
        srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        srv.bind(self.control_sock)
        srv.listen(8)
        while self.running:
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
            cmd = req.get("cmd")
            if cmd == "arm":
                resp = self.arm(float(req["duration_sec"]))
            elif cmd == "disarm":
                resp = self.disarm()
            elif cmd == "status":
                resp = self.status()
            else:
                resp = {"ok": False, "error": f"unknown cmd {cmd}"}
            conn.sendall((json.dumps(resp) + "\n").encode())
        except Exception:
            pass
        finally:
            try:
                conn.close()
            except Exception:
                pass

    # ---------- proxying ----------
    def serve(self):
        self.running = True
        threading.Thread(target=self.serve_control, daemon=True).start()
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("127.0.0.1", self.listen_port))
        srv.listen(64)
        self.listen_port = srv.getsockname()[1]
        while self.running:
            try:
                conn, _ = srv.accept()
            except OSError:
                return
            threading.Thread(target=self._handle, args=(conn,),
                             daemon=True).start()

    def _handle(self, conn):
        try:
            conn.settimeout(30)
            buf = b""
            while b"\r\n\r\n" not in buf:
                chunk = conn.recv(65536)
                if not chunk:
                    return
                buf += chunk
            head, _, rest = buf.partition(b"\r\n\r\n")
            first = head.decode("latin1").splitlines()[0]
            parts = first.split(" ")
            if len(parts) < 2 or parts[0].upper() != "CONNECT":
                conn.sendall(b"HTTP/1.1 405 Method Not Allowed\r\n\r\n")
                return
            hostport = parts[1]
            host, _, port = hostport.partition(":")
            port = int(port or "443")
            if self.is_upstream(host) and self.is_armed():
                self.log({"at": time.time(), "event": "connect",
                          "host": host, "action": "disrupted"})
                return  # close without response: connection reset for the client
            upstream = self._open_upstream(host, port)
            self.log({"at": time.time(), "event": "connect",
                      "host": host, "action": "tunneled"})
            conn.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
            if rest:
                upstream.sendall(rest)
            self._tunnel(conn, upstream)
        except Exception:
            pass
        finally:
            try:
                conn.close()
            except Exception:
                pass

    def _open_upstream(self, host, port):
        """Open the upstream leg, chaining through the sandbox egress
        proxy when configured (CONNECT to the egress proxy first)."""
        if not self.chain_proxy:
            return socket.create_connection((host, port), timeout=30)
        up = socket.create_connection(
            (self.chain_proxy["host"], self.chain_proxy["port"]), timeout=30)
        lines = [f"CONNECT {host}:{port} HTTP/1.1", f"Host: {host}:{port}"]
        if self.chain_proxy.get("auth"):
            lines.append(f"Proxy-Authorization: Basic {self.chain_proxy['auth']}")
        up.sendall(("\r\n".join(lines) + "\r\n\r\n").encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = up.recv(65536)
            if not chunk:
                up.close()
                raise ConnectionError("egress proxy closed during CONNECT")
            buf += chunk
        status_line = buf.decode("latin1").splitlines()[0]
        if " 200 " not in status_line:
            up.close()
            raise ConnectionError(f"egress proxy refused CONNECT: {status_line}")
        return up

    @staticmethod
    def _tunnel(a, b):
        sockets = [a, b]
        try:
            while True:
                ready, _, _ = select.select(sockets, [], [], 60)
                if not ready:
                    return
                for s in ready:
                    data = s.recv(65536)
                    if not data:
                        return
                    (b if s is a else a).sendall(data)
        except Exception:
            return
        finally:
            for s in sockets:
                try:
                    s.close()
                except Exception:
                    pass

    def stop(self):
        self.running = False


def proxy_control(sock_path, cmd, timeout=10, **kw):
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(timeout)
    s.connect(sock_path)
    s.sendall((json.dumps({"cmd": cmd, **kw}) + "\n").encode())
    buf = b""
    while b"\n" not in buf:
        chunk = s.recv(65536)
        if not chunk:
            break
        buf += chunk
    s.close()
    return json.loads(buf.decode().splitlines()[0])


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--control-sock", required=True)
    ap.add_argument("--log", required=True)
    args = ap.parse_args()
    proxy = DisruptionProxy(args.port, args.control_sock, args.log,
                            chain_proxy=_chain_proxy_from_env())
    proxy.serve()


if __name__ == "__main__":
    main()

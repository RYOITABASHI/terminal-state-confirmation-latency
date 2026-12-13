import os, socket, tempfile, threading, time, unittest

import tests  # noqa: F401
from proxy import DisruptionProxy, proxy_control


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


class EchoServer(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.port = free_port()
        self.srv = socket.socket()
        self.srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.srv.bind(("127.0.0.1", self.port))
        self.srv.listen(8)

    def run(self):
        while True:
            try:
                conn, _ = self.srv.accept()
            except OSError:
                return
            threading.Thread(target=self._echo, args=(conn,), daemon=True).start()

    @staticmethod
    def _echo(conn):
        try:
            data = conn.recv(4096)
            conn.sendall(b"echo:" + data)
        except Exception:
            pass
        finally:
            conn.close()


def connect_via_proxy(proxy_port, target):
    s = socket.create_connection(("127.0.0.1", proxy_port), timeout=5)
    s.sendall(f"CONNECT {target} HTTP/1.1\r\nHost: {target}\r\n\r\n".encode())
    s.settimeout(5)
    return s


class TestProxy(unittest.TestCase):
    def setUp(self):
        self.echo = EchoServer()
        self.echo.start()
        tmp = tempfile.mkdtemp()
        self.proxy = DisruptionProxy(0, os.path.join(tmp, "ctl.sock"),
                                     os.path.join(tmp, "log.jsonl"),
                                     upstream_hosts=("127.0.0.1",))
        self.thread = threading.Thread(target=self.proxy.serve, daemon=True)
        self.thread.start()
        for _ in range(100):
            if self.proxy.listen_port and os.path.exists(self.proxy.control_sock):
                break
            time.sleep(0.05)

    def test_tunnel_passes_traffic(self):
        s = connect_via_proxy(self.proxy.listen_port,
                              f"127.0.0.1:{self.echo.port}")
        resp = s.recv(4096)
        self.assertIn(b"200", resp)
        s.sendall(b"hello")
        self.assertEqual(s.recv(4096), b"echo:hello")
        s.close()

    def test_armed_window_disrupts_upstream(self):
        resp = proxy_control(self.proxy.control_sock, "arm", duration_sec=30)
        self.assertTrue(resp["ok"])
        s = connect_via_proxy(self.proxy.listen_port,
                              f"127.0.0.1:{self.echo.port}")
        try:
            data = s.recv(4096)
            self.assertEqual(data, b"")  # closed without a 200: disrupted
        except (ConnectionResetError, socket.timeout):
            pass
        s.close()
        proxy_control(self.proxy.control_sock, "disarm")
        s2 = connect_via_proxy(self.proxy.listen_port,
                               f"127.0.0.1:{self.echo.port}")
        self.assertIn(b"200", s2.recv(4096))
        s2.close()

    def test_non_upstream_host_not_disrupted(self):
        self.proxy.upstream_hosts = ("example.invalid",)
        proxy_control(self.proxy.control_sock, "arm", duration_sec=30)
        s = connect_via_proxy(self.proxy.listen_port,
                              f"127.0.0.1:{self.echo.port}")
        self.assertIn(b"200", s.recv(4096))
        s.close()


if __name__ == "__main__":
    unittest.main()

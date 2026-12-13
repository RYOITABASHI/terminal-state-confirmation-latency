"""Client helpers for the notification shim (W2): arm operations and
read the independent shim log."""
import json, socket


def shim_control(sock_path, cmd, timeout=10, **kw):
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


def read_shim_log(log_path):
    try:
        with open(log_path) as f:
            return [json.loads(line) for line in f if line.strip()]
    except FileNotFoundError:
        return []


def log_counts(log_path):
    counts = {}
    for rec in read_shim_log(log_path):
        counts[rec["action"]] = counts.get(rec["action"], 0) + 1
    return counts

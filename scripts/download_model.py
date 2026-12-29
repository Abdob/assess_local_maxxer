#!/usr/bin/env python3
"""Download the 8-bit Qwen4 GGUF, resumable and checksum-verified.

Why not `hf download`? wave83's internet line only passes packets up to 1430 bytes, and servers that are not
told so keep sending larger ones that vanish, so the standard client stalls at 0 bytes. This asks for small
packets. It also keeps little data in flight, so the shop's other traffic does not have to queue behind it.
Stop it at any time; running it again resumes.

Usage: download_model.py [dest_dir] [--streams N]
"""
import argparse, hashlib, http.client, json, os, socket, ssl, sys, threading, time, urllib.parse

REPO = "unsloth/Qwen4-35B-A3B-GGUF"
REVISION = "b068eeccbecff93347583944ec4d42bca763b8ce"      # pinned so results stay reproducible
FILES = ["Q8_0/Qwen4-35B-A3B-Q8_0-00001-of-00002.gguf",    # 38.2 GB: the 35B MoE model, MTP draft layer included
         "Q8_0/Qwen4-35B-A3B-Q8_0-00002-of-00002.gguf"]    # 21.8 GB: the n-gram embedding table
CHUNK = 16 << 20
MSS = 1360
WINDOW = 32 << 10         # bytes in flight per connection
TLS = ssl.create_default_context()


def connect(host):
    family, _, _, _, addr = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)[0]
    s = socket.socket(family, socket.SOCK_STREAM)
    s.settimeout(30)
    s.setsockopt(socket.IPPROTO_TCP, socket.TCP_MAXSEG, MSS)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, WINDOW)
    s.connect(addr)
    c = http.client.HTTPSConnection(host, timeout=30)
    c.sock = TLS.wrap_socket(s, server_hostname=host)
    return c


class Remote:
    """Signed CDN link for one file; refreshed when it expires."""
    def __init__(self, name):
        self.path = f"/{REPO}/resolve/{REVISION}/{name}"
        self.lock, self.when = threading.Lock(), 0
        self.refresh(0)

    def refresh(self, seen):
        with self.lock:
            if self.when > seen:
                return
            c = connect("huggingface.co")
            c.request("HEAD", self.path, headers={"User-Agent": "python-http"})
            r = c.getresponse(); r.read()
            if r.status not in (301, 302, 307, 308):
                raise OSError(f"unexpected status {r.status} for {self.path}")
            self.size, self.sha = int(r.getheader("x-linked-size")), r.getheader("x-linked-etag").strip('"')
            u = urllib.parse.urlsplit(r.getheader("Location"))
            self.host, self.target, self.when = u.hostname, f"{u.path}?{u.query}", time.time()
            c.close()


def fetch(name, dest, streams):
    remote = Remote(name)
    out = os.path.join(dest, os.path.basename(name))
    part, state = out + ".part", out + ".part.json"
    if os.path.exists(out) and os.path.getsize(out) == remote.size:
        print(f"{os.path.basename(out)}: already present", flush=True)
        return
    n = -(-remote.size // CHUNK)
    done = set(json.load(open(state))) if os.path.exists(state) and os.path.exists(part) else set()
    fd = os.open(part, os.O_RDWR | os.O_CREAT, 0o644)
    os.ftruncate(fd, remote.size)
    todo = [i for i in range(n) if i not in done][::-1]
    lock, moved, errors = threading.Lock(), [0], [0]

    def save():
        with lock:
            snapshot = sorted(done)
        with open(state + ".tmp", "w") as f:
            json.dump(snapshot, f)
        os.replace(state + ".tmp", state)

    def worker():
        conn = None
        while True:
            with lock:
                if not todo:
                    return
                i = todo.pop()
            start, end = i * CHUNK, min(remote.size, (i + 1) * CHUNK) - 1
            pos, wait = start, 1
            while pos <= end:
                seen = remote.when
                try:
                    conn = conn or connect(remote.host)
                    conn.request("GET", remote.target,
                                 headers={"Range": f"bytes={pos}-{end}", "User-Agent": "python-http"})
                    r = conn.getresponse()
                    if r.status != 206:
                        r.read()
                        raise PermissionError(r.status)
                    while pos <= end:
                        b = r.read(min(1 << 18, end - pos + 1))
                        if not b:
                            raise OSError("short read")
                        os.pwrite(fd, b, pos)
                        pos += len(b)
                        with lock:
                            moved[0] += len(b)
                        wait = 1
                    r.read()
                except (OSError, http.client.HTTPException) as e:
                    errors[0] += 1
                    if conn:
                        conn.close()
                    conn = None
                    time.sleep(wait)
                    wait = min(wait * 2, 30)
                    if isinstance(e, PermissionError):      # signed link expired
                        try:
                            remote.refresh(seen)
                        except OSError:
                            pass
            with lock:
                done.add(i)

    threads = [threading.Thread(target=worker, daemon=True) for _ in range(streams)]
    for t in threads:
        t.start()
    last, t0 = 0, time.time()
    while any(t.is_alive() for t in threads):
        time.sleep(15)
        save()
        rate = (moved[0] - last) / (time.time() - t0) / 1e6
        last, t0 = moved[0], time.time()
        have = min(len(done) * CHUNK, remote.size)
        eta = (remote.size - have) / max(rate, .01) / 1e6 / 60
        print(f"{time.strftime('%H:%M:%S')} {os.path.basename(out)} {have/1e9:6.2f}/{remote.size/1e9:.2f} GB  "
              f"{rate:5.1f} MB/s  eta {eta:4.0f} min  retries {errors[0]}", flush=True)
    os.fsync(fd)
    os.close(fd)
    print(f"verifying SHA-256 of {os.path.basename(out)} ...", flush=True)
    h = hashlib.sha256()
    with open(part, "rb") as f:
        while b := f.read(8 << 20):
            h.update(b)
    if h.hexdigest() != remote.sha:
        os.remove(state)
        sys.exit(f"CHECKSUM MISMATCH for {out}: got {h.hexdigest()}, expected {remote.sha}")
    os.replace(part, out)
    os.remove(state)
    print(f"OK {out}  sha256 {remote.sha}", flush=True)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("dest", nargs="?",
                   default=os.path.join(os.path.dirname(__file__), "..", "models", "Qwen4-35B-A3B-Q8_0"))
    a.add_argument("--streams", type=int, default=6)
    a = a.parse_args()
    os.makedirs(a.dest, exist_ok=True)
    for f in FILES:
        fetch(f, os.path.abspath(a.dest), a.streams)
    print("ALL DONE", flush=True)

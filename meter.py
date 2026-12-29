"""Measure how a running llama-server uses VRAM, system RAM and the PCIe link between them.

    .venv/bin/python meter.py            live view, one line per second, Ctrl-C to stop

PCIe numbers come from the GPU's hardware byte counters, so they are totals, not sampled rates. They cover
the whole GPU (the VST recorder's video decoding included), so idle_rate() measures that background first
and callers subtract it. The counters include PCIe packet overhead: copying 8.00 GiB reads as 8.55 GiB.
"""
import bisect, os, subprocess, sys, threading, time
import pynvml as nv

TX, RX = 197, 198          # NVML_FI_DEV_PCIE_COUNT_{TX,RX}_BYTES, from the GPU's point of view
WRAP = 1 << 32             # the counters are 32-bit
GiB = 2 ** 30


def server_pid():
    out = subprocess.run(["pgrep", "-x", "llama-server"], capture_output=True, text=True).stdout.split()
    if not out:
        sys.exit("llama-server is not running (start it with ./serve.sh)")
    return int(out[0])


def _kib(path, keys):
    found = {}
    with open(path) as f:
        for line in f:
            k, _, v = line.partition(":")
            if k in keys:
                found[k] = int(v.split()[0]) * 1024
    return found


class Meter:
    def __init__(self, pid=None, period=0.02):
        nv.nvmlInit()
        self.pid, self.period = pid or server_pid(), period
        gpus = [nv.nvmlDeviceGetHandleByIndex(i) for i in range(nv.nvmlDeviceGetCount())]
        self.gpu = next((g for g in gpus if self._vram(g)), gpus[0])       # the card the server runs on
        self.t, self.to_gpu, self.from_gpu = [], [], []       # cumulative bytes over time
        self.mem = []                                         # (time, sample) at 2 Hz
        self.max_gap = 0.0
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    # -- sampling -----------------------------------------------------------------------------------
    def _vram(self, gpu):
        return sum(p.usedGpuMemory or 0 for p in nv.nvmlDeviceGetComputeRunningProcesses(gpu) if p.pid == self.pid)

    def _counters(self):
        v = nv.nvmlDeviceGetFieldValues(self.gpu, [RX, TX])
        return v[0].value.uiVal, v[1].value.uiVal

    def memory(self):
        gpu = nv.nvmlDeviceGetMemoryInfo(self.gpu)
        p = _kib(f"/proc/{self.pid}/status", {"VmRSS", "RssAnon", "RssFile", "RssShmem", "VmSwap"})
        m = _kib("/proc/meminfo", {"MemTotal", "MemAvailable"})
        with open(f"/proc/{self.pid}/io") as f:
            disk = int(next(line for line in f if line.startswith("read_bytes")).split()[1])
        return {"vram_server": self._vram(self.gpu), "vram_all": gpu.used, "vram_total": gpu.total, "ram_server": p["VmRSS"],
                "ram_model_file": p["RssFile"], "ram_other": p["RssAnon"] + p["RssShmem"], "swap": p["VmSwap"],
                "ram_available": m["MemAvailable"], "ram_total": m["MemTotal"], "disk_read": disk}

    def _run(self):
        rx0, tx0 = self._counters()
        rx = tx = 0
        next_mem = 0.0
        while not self._stop.is_set():
            r, s = self._counters()
            now = time.time()
            rx += (r - rx0) % WRAP
            tx += (s - tx0) % WRAP
            rx0, tx0 = r, s
            if self.t:
                self.max_gap = max(self.max_gap, now - self.t[-1])
            self.t.append(now); self.to_gpu.append(rx); self.from_gpu.append(tx)
            if now >= next_mem:
                try:
                    self.mem.append((now, self.memory()))
                except (OSError, StopIteration):               # server went away
                    pass
                next_mem = now + 0.5
            time.sleep(self.period)

    def __enter__(self):
        self._thread.start()
        while len(self.t) < 2:
            time.sleep(0.01)
        return self

    def __exit__(self, *_):
        self._stop.set()
        self._thread.join()

    # -- queries ------------------------------------------------------------------------------------
    def moved(self, t0, t1):
        """(bytes RAM->GPU, bytes GPU->RAM) between two times.time() stamps."""
        n = len(self.t)
        def at(series, when):
            i = min(max(bisect.bisect_left(self.t, when, 0, n), 1), n - 1)
            a, b = self.t[i - 1], self.t[i]
            f = min(max((when - a) / (b - a), 0), 1) if b > a else 0
            return series[i - 1] + f * (series[i] - series[i - 1])
        return at(self.to_gpu, t1) - at(self.to_gpu, t0), at(self.from_gpu, t1) - at(self.from_gpu, t0)

    def idle_rate(self, seconds=6):
        """Background (bytes/s to GPU, bytes/s from GPU) while the model is idle."""
        t0 = time.time()
        time.sleep(seconds)
        a, b = self.moved(t0, t0 + seconds)
        return a / seconds, b / seconds

    def peak(self, key, t0=0, t1=float("inf")):
        return max((m[key] for t, m in self.mem if t0 <= t <= t1), default=0)

    def link(self):
        gen, width = nv.nvmlDeviceGetCurrPcieLinkGeneration(self.gpu), nv.nvmlDeviceGetCurrPcieLinkWidth(self.gpu)
        name = nv.nvmlDeviceGetName(self.gpu)
        return {"gpu": name if isinstance(name, str) else name.decode(), "pcie_gen": gen, "pcie_lanes": width}


def main():
    with Meter() as m:
        info = m.link()
        print(f"{info['gpu']}, PCIe gen{info['pcie_gen']} x{info['pcie_lanes']}, llama-server pid {m.pid}")
        print("  VRAM model  VRAM all   RAM model file  RAM other  RAM free | PCIe RAM->GPU   GPU->RAM | disk read")
        prev, disk = time.time(), m.memory()["disk_read"]
        try:
            while True:
                time.sleep(1)
                now, s = time.time(), m.memory()
                a, b = m.moved(prev, now)
                print(f"{s['vram_server']/GiB:9.2f} G {s['vram_all']/GiB:7.2f} G {s['ram_model_file']/GiB:13.2f} G "
                      f"{s['ram_other']/GiB:8.2f} G {s['ram_available']/GiB:7.1f} G | {a/(now-prev)/1e6:9.0f} MB/s "
                      f"{b/(now-prev)/1e6:6.0f} MB/s | {(s['disk_read']-disk)/(now-prev)/1e6:5.0f} MB/s", flush=True)
                prev, disk = now, s["disk_read"]
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()

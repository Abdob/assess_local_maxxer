"""Run the example agent workloads on the local Qwen4 server and report memory use and VRAM<->RAM traffic.

    .venv/bin/python run_workloads.py                 both workloads
    .venv/bin/python run_workloads.py incident        just one
    .venv/bin/python run_workloads.py --effort high   more thinking per step (default: low)
    .venv/bin/python run_workloads.py --server dgx-spark=http://ADDRESS:30000/v1
                                                      on another machine's OpenAI-compatible server: speed only

Results go to results/<card>/: one .json with the numbers and one .md with the full transcript per workload.
<card> is the card's name, plus the size if the server was limited to part of it, such as rtx-a6000-as-24gb, or the name
given with --server.
"""
import argparse, contextlib, json, os, re, shutil, sys, tempfile, time

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "workloads", "incident"))
from agent import URL, Sandbox, run_agent
from generate import generate
from meter import GiB, Meter


def setup_bugfix(folder):
    shutil.copytree(os.path.join(ROOT, "workloads/bugfix/project"), folder, dirs_exist_ok=True)


def check_bugfix(folder, _):
    """Run the original tests and the hidden ones on the agent's code, in a fresh sandbox."""
    if not os.path.isdir(os.path.join(folder, "tinyq")):
        return {"tinyq/ still exists": False}
    with tempfile.TemporaryDirectory() as clean:
        setup_bugfix(clean)
        shutil.rmtree(os.path.join(clean, "tinyq"))
        shutil.copytree(os.path.join(folder, "tinyq"), os.path.join(clean, "tinyq"))
        shutil.copy(os.path.join(ROOT, "workloads/bugfix/hidden_tests.py"), clean)
        with Sandbox(clean) as box:
            runs = {"project": box.sh(["python3", "-m", "unittest"]), "hidden": box.sh(["python3", "hidden_tests.py"])}
    return {f"{k} tests: {out.strip().splitlines()[-1]} ({''.join(re.findall('Ran .* tests?', out))})": code == 0
            for k, (code, out) in runs.items()}


def check_incident(folder, truth):
    try:
        with open(os.path.join(folder, "report.json")) as f:
            report = dict(json.load(f))
    except (OSError, ValueError, TypeError) as e:
        return {f"report.json readable ({type(e).__name__})": False}
    return {f"{k} = {v}" if report.get(k) == v else f"{k}: expected {v}, got {report.get(k)}": report.get(k) == v
            for k, v in truth.items()}


WORKLOADS = {"bugfix": (setup_bugfix, check_bugfix), "incident": (generate, check_incident)}


def server_setup(meter):
    """Folder name for this card, and the settings the server was started with."""
    with open(f"/proc/{meter.pid}/environ") as f:
        limit = int(dict(x.split("=", 1) for x in f.read().split("\0") if "=" in x).get("VRAM") or 0)
    with open(f"/proc/{meter.pid}/cmdline") as f:
        args = f.read().split("\0")
    flag = lambda name: next((float(b) for a, b in zip(args, args[1:]) if a == name), None)
    name = meter.link()["gpu"].lower().replace("nvidia ", "").replace(" ", "-")
    if 0 < limit * 2**20 < meter.memory()["vram_total"]:
        name += f"-as-{round(limit / 1024)}gb"
    else:
        limit = None
    return name, {"vram_limit_MiB": limit, "context_tokens": flag("-c"), "expert_cache_MiB": flag("--moe-cache-mib"),
                  "cpu_share": flag("--moe-cache-cpu-share")}


def speed(turns, t0, t1):
    """Totals for one run on any server."""
    tot = lambda k: sum(t[k] for t in turns)
    phases = {}
    for name, tokens, secs in (("reading", tot("prompt_n"), sum(t["prompt_end"] - t["start"] for t in turns)),
                               ("writing", tot("predicted_n"), sum(t["end"] - t["prompt_end"] for t in turns))):
        phases[name] = {"tokens": tokens, "seconds": round(secs, 1), "tokens_per_s": round(tokens / secs, 1) if secs else 0}
    return {"seconds": round(t1 - t0, 1), "turns": len(turns), "tokens_read": tot("prompt_n"), "tokens_written": tot("predicted_n"),
            "tokens_reused_from_cache": tot("cache_n"),
            "largest_context": max(t["cache_n"] + t["prompt_n"] + t["predicted_n"] for t in turns), **phases}


def measure(meter, idle, turns, t0, t1):
    """Totals for one run on this machine. PCIe figures have the background traffic of other GPU users subtracted."""
    def traffic(spans):
        up = down = secs = 0
        for a, b in spans:
            x, y = meter.moved(a, b)
            up, down, secs = up + max(0, x - idle[0] * (b - a)), down + max(0, y - idle[1] * (b - a)), secs + b - a
        return up, down, secs
    tot = lambda k: sum(t[k] for t in turns)
    read, wrote = tot("prompt_n"), tot("predicted_n")
    phases = {}
    for name, spans, tokens in (("reading", [(t["start"], t["prompt_end"]) for t in turns], read),
                                ("writing", [(t["prompt_end"], t["end"]) for t in turns], wrote)):
        up, down, secs = traffic(spans)
        phases[name] = {"tokens": tokens, "seconds": round(secs, 1), "tokens_per_s": round(tokens / secs, 1) if secs else 0,
                        "ram_to_gpu_GB": round(up / 1e9, 2), "gpu_to_ram_GB": round(down / 1e9, 2),
                        "ram_to_gpu_MB_per_token": round(up / 1e6 / max(tokens, 1), 2),
                        "gpu_to_ram_MB_per_token": round(down / 1e6 / max(tokens, 1), 2),
                        "ram_to_gpu_MB_per_s": round(up / 1e6 / secs) if secs else 0}
    up, down, _ = traffic([(t0, t1)])
    peak = lambda k: round(meter.peak(k, t0, t1) / GiB, 2)
    mem = [m for t, m in meter.mem if t0 <= t <= t1]
    return {
        "seconds": round(t1 - t0, 1), "turns": len(turns), "tokens_read": read, "tokens_reused_from_cache": tot("cache_n"),
        "tokens_written": wrote, "largest_context": max(t["cache_n"] + t["prompt_n"] + t["predicted_n"] for t in turns),
        "drafted": tot("draft_n"), "drafts_accepted": tot("draft_n_accepted"),
        "vram_GiB": {"model_server": peak("vram_server"), "whole_card": peak("vram_all"), "card_size": peak("vram_total")},
        "ram_GiB": {"model_server": peak("ram_server"), "of_which_model_file": peak("ram_model_file"),
                    "lowest_available": round(min(m["ram_available"] for m in mem) / GiB, 2), "installed": peak("ram_total")},
        "pcie": {**meter.link(), "total_ram_to_gpu_GB": round(up / 1e9, 2), "total_gpu_to_ram_GB": round(down / 1e9, 2), **phases,
                 "background_subtracted_MB_per_s": [round(x / 1e6, 1) for x in idle],
                 "counter_reliable": meter.max_gap < 0.12},
        "disk_read_GB": round((mem[-1]["disk_read"] - mem[0]["disk_read"]) / 1e9, 2),
    }


def transcript(path, name, result, messages):
    with open(path, "w") as f:
        f.write(f"# {name}: {'passed' if result['passed'] else 'FAILED'}\n\n")
        for m in messages[1:]:
            if m["role"] == "tool":
                f.write(f"**Tool result**\n\n````\n{m['content'][:3000]}\n````\n\n")
                continue
            f.write(f"## {'Task' if m['role'] == 'user' else 'Qwen4'}\n\n")
            if m.get("reasoning_content"):
                f.write("> " + m["reasoning_content"].strip().replace("\n", "\n> ") + "\n\n")
            f.write((m.get("content") or "") + "\n\n")
            for c in m.get("tool_calls") or []:
                f.write(f"**{c['function']['name']}**\n\n````\n{c['function']['arguments'][:3000]}\n````\n\n")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("names", nargs="*", metavar="workload", help="bugfix, incident (default: both)")
    p.add_argument("--effort", default="low", choices=("off", "low", "high", "xhigh"))
    p.add_argument("--server", metavar="NAME=URL", help="run on another machine's server and measure speed only")
    a = p.parse_args()
    other, _, url = (a.server or "").partition("=")
    if a.server and not url:
        p.error("--server needs NAME=URL")
    names = a.names or list(WORKLOADS)
    if set(names) - set(WORKLOADS):
        p.error(f"unknown workload; choose from {', '.join(WORKLOADS)}")
    failed = 0
    for name in names:
        prepare, check = WORKLOADS[name]
        with open(os.path.join(ROOT, "workloads", name, "task.md")) as f:
            task = f.read()
        with tempfile.TemporaryDirectory(prefix=f"qwen4-{name}-") as folder, \
                contextlib.nullcontext() if other else Meter() as meter:
            truth = prepare(folder)
            card, settings = (other, None) if other else server_setup(meter)
            out = os.path.join(ROOT, "results", card)
            os.makedirs(out, exist_ok=True)
            print(f"\n=== {name}", flush=True)
            idle = None if other else meter.idle_rate()
            with Sandbox(folder) as box:
                t0 = time.time()
                answer, turns, messages = run_agent(task, box, effort=a.effort, log=lambda s: print(s, flush=True), url=url or URL)
                t1 = time.time()
            checks = check(folder, truth)
            result = {"workload": name, "passed": all(checks.values()), "checks": checks, "effort": a.effort, "server": settings,
                      "date": time.strftime("%Y-%m-%d %H:%M"),
                      **(speed(turns, t0, t1) if other else measure(meter, idle, turns, t0, t1)), "answer": answer}
        failed += not result["passed"]
        with open(os.path.join(out, f"{name}.json"), "w") as f:
            json.dump(result, f, indent=2)
        transcript(os.path.join(out, f"{name}.md"), name, result, messages)
        r = result
        print(f"\n  {'PASSED' if r['passed'] else 'FAILED'} in {r['seconds']:.0f} s, {r['turns']} turns")
        for k, ok in checks.items():
            print(f"    [{'ok' if ok else 'XX'}] {k}")
        if other:
            for ph in ("reading", "writing"):
                print(f"    {ph}: {r[ph]['tokens']} tokens at {r[ph]['tokens_per_s']} tok/s")
            continue
        c = r["pcie"]
        print(f"  VRAM   {r['vram_GiB']['model_server']} GiB for the model, {r['vram_GiB']['whole_card']} of {r['vram_GiB']['card_size']} GiB on the card")
        print(f"  RAM    {r['ram_GiB']['model_server']} GiB for the model, {r['ram_GiB']['lowest_available']} of {r['ram_GiB']['installed']} GiB still available")
        print(f"  PCIe   {c['total_ram_to_gpu_GB']} GB RAM->GPU, {c['total_gpu_to_ram_GB']} GB GPU->RAM")
        for ph in ("reading", "writing"):
            s = c[ph]
            print(f"    {ph}: {s['tokens']} tokens at {s['tokens_per_s']} tok/s, "
                  f"{s['ram_to_gpu_MB_per_token']} MB to GPU and {s['gpu_to_ram_MB_per_token']} MB back per token")
    print(f"\nDetails: {os.path.relpath(out)}/")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

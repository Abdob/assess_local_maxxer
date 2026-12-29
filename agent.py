"""A small tool-calling agent for the local Qwen4 server, plus the sandbox its tools run in.

Everything the model does goes through three tools, and all three execute inside a container with no network,
no view of the host's files except its own task folder, no privileges, and memory and process limits.
The container image is empty (34 kB): the host's /usr is mounted read-only, so nothing has to be downloaded.
"""
import json, os, subprocess, time
from openai import BadRequestError, OpenAI

URL = os.environ.get("QWEN4_URL", "http://127.0.0.1:8080/v1")
IMAGE = "qwen4-agent-sandbox"
MAX_OUTPUT = 10000        # characters of tool output handed back to the model per call
MAX_REPLY = 16384         # tokens the model may write per turn, so a reply that never ends is stopped

TOOLS = [{"type": "function", "function": f} for f in (
    {"name": "run_command", "description": "Run a bash command in the task folder and return its output. Python 3, grep, "
     "sed, awk and sort are available. There is no network. Commands are stopped after 60 seconds.",
     "parameters": {"type": "object", "required": ["command"], "properties": {"command": {"type": "string"}}}},
    {"name": "read_file", "description": "Read lines from a text file. Returns up to 400 lines, numbered.",
     "parameters": {"type": "object", "required": ["path"], "properties": {
         "path": {"type": "string"}, "start_line": {"type": "integer", "description": "first line, default 1"}}}},
    {"name": "write_file", "description": "Create or overwrite a text file with the given content.",
     "parameters": {"type": "object", "required": ["path", "content"], "properties": {
         "path": {"type": "string"}, "content": {"type": "string"}}}},
)]


class Sandbox:
    def __init__(self, folder):
        self.folder = os.path.abspath(folder)

    def __enter__(self):
        if subprocess.run(["docker", "image", "inspect", IMAGE], capture_output=True).returncode:
            tree = "mkdir -p usr etc/alternatives proc dev sys tmp work && ln -s usr/bin bin && ln -s usr/lib lib && ln -s usr/lib64 lib64"
            subprocess.run(f'd=$(mktemp -d) && cd "$d" && {tree} && tar c . | docker import - {IMAGE} && rm -r "$d"',
                           shell=True, check=True, stdout=subprocess.DEVNULL)
        self.id = subprocess.run(
            ["docker", "run", "-d", "--rm", "--network", "none", "--read-only", "--cap-drop", "ALL",
             "--security-opt", "no-new-privileges", "--user", f"{os.getuid()}:{os.getgid()}",
             "--pids-limit", "128", "--memory", "1g", "--cpus", "2", "--tmpfs", "/tmp",
             "-v", "/usr:/usr:ro", "-v", "/etc/alternatives:/etc/alternatives:ro", "-v", f"{self.folder}:/work", "-w", "/work",
             "-e", "PATH=/usr/bin", "-e", "HOME=/tmp", "-e", "PYTHONDONTWRITEBYTECODE=1", IMAGE, "/usr/bin/sleep", "infinity"],
            check=True, capture_output=True, text=True).stdout.strip()
        return self

    def __exit__(self, *_):
        subprocess.run(["docker", "kill", self.id], capture_output=True)

    def sh(self, args, stdin=None):
        r = subprocess.run(["docker", "exec", "-i", self.id, "/usr/bin/timeout", "60", *args], input=stdin,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
        return r.returncode, r.stdout

    def call(self, name, args):
        if name == "run_command":
            code, out = self.sh(["bash", "-c", args["command"]])
            out = f"{out}\n[exit code {code}]"
        elif name == "read_file":
            first = max(1, int(args.get("start_line") or 1))
            code, out = self.sh(["awk", "-v", f"a={first}", 'NR>=a && NR<a+400 {printf "%d\\t%s\\n", NR, $0} END {print "[file has " NR " lines]"}',
                                 args["path"]])
        elif name == "write_file":
            code, out = self.sh(["bash", "-c", 'mkdir -p "$(dirname "$1")" && cat > "$1" && echo "wrote $(wc -c < "$1") bytes to $1"',
                                 "_", args["path"]], stdin=args["content"])
        else:
            return f"unknown tool {name}"
        if len(out) > MAX_OUTPUT:
            out = f"{out[:MAX_OUTPUT // 2]}\n... [{len(out) - MAX_OUTPUT} characters cut] ...\n{out[-MAX_OUTPUT // 2:]}"
        return out


def ask(client, seen, **request):
    """One reply as (message, finish reason, timings). llama.cpp sends exact timings. For other servers they come from
    the stream: up to its first piece counts as reading, the rest as writing, and the `seen` tokens as cached."""
    start, first, said, calls, finish, usage, timings = time.time(), None, {"role": "assistant", "content": ""}, {}, None, None, None
    for chunk in client.chat.completions.create(stream=True, stream_options={"include_usage": True}, **request):
        first = first or time.time()
        usage, timings = chunk.usage or usage, (chunk.model_extra or {}).get("timings") or timings
        for choice in chunk.choices:
            finish, delta = choice.finish_reason or finish, choice.delta.model_dump(exclude_none=True)
            for k in ("content", "reasoning_content"):
                if delta.get(k):
                    said[k] = said.get(k, "") + delta[k]
            for part in delta.get("tool_calls") or []:
                call = calls.setdefault(part["index"], {"id": "", "type": "function", "function": {"name": "", "arguments": ""}})
                call["id"] = part.get("id") or call["id"]
                for k in ("name", "arguments"):
                    call["function"][k] += part.get("function", {}).get(k) or ""
    if calls:
        said["tool_calls"] = [calls[i] for i in sorted(calls)]
    if not timings:
        cached, end = min(seen, usage.prompt_tokens), time.time()
        timings = {"cache_n": cached, "prompt_n": usage.prompt_tokens - cached, "prompt_ms": (first - start) * 1000,
                   "predicted_n": usage.completion_tokens, "predicted_ms": (end - first) * 1000,
                   "predicted_per_second": usage.completion_tokens / max(end - first, .001)}
    return said, finish, timings


def run_agent(task, sandbox, max_turns=60, effort="low", log=print, url=URL):
    """Run the tool-calling loop until the model answers without a tool call. Returns (answer, turns, messages)."""
    client = OpenAI(base_url=url, api_key="local", timeout=3600, max_retries=0)
    model = client.models.list().data[0].id
    messages = [{"role": "system", "content": "You are a careful engineer working through tools in a task folder. "
                 "Inspect before you change anything, verify your work by running it, and finish with a short summary."},
                {"role": "user", "content": task}]
    thinking = {"enable_thinking": False} if effort == "off" else {"reasoning_effort": effort}
    turns = []
    for n in range(1, max_turns + 1):
        start = time.time()
        seen = sum(turns[-1][k] for k in ("cache_n", "prompt_n", "predicted_n")) if turns else 0
        try:
            # the reasoning goes back too, so the server's cached prefix stays valid and only new text is processed
            said, finish, tm = ask(client, seen, model=model, messages=messages, tools=TOOLS, seed=n, max_tokens=MAX_REPLY,
                                   extra_body={"chat_template_kwargs": thinking})
        except BadRequestError as e:                 # in practice: the conversation no longer fits the context
            return f"(stopped: {e})", turns, messages
        turns.append({"start": start, "prompt_end": start + tm["prompt_ms"] / 1000, "end": time.time(),
                      **{k: tm.get(k, 0) for k in ("cache_n", "prompt_n", "prompt_ms", "predicted_n", "predicted_ms",
                                                   "draft_n", "draft_n_accepted")}})
        messages.append(said)
        head = (f"  turn {n:2d}: read {tm['prompt_n']:5d} new tokens in {tm['prompt_ms']/1000:5.1f}s, "
                f"wrote {tm['predicted_n']:4d} at {tm['predicted_per_second']:4.1f} tok/s")
        if "tool_calls" not in said:
            if finish == "length":
                log(f"{head} | cut off")
                messages.append({"role": "user", "content": "Your reply was too long and was cut off. Continue, briefly."})
                continue
            log(f"{head} | done")
            return said["content"], turns, messages
        for call in said["tool_calls"]:
            name = call["function"]["name"]
            try:
                args = json.loads(call["function"]["arguments"])
                result = sandbox.call(name, args)
                what = args.get("command") or args.get("path")
            except json.JSONDecodeError as e:            # the server rejects a history with broken arguments in it
                call["function"]["arguments"] = "{}"
                result, what = f"invalid tool call, the arguments were not valid JSON: {e}", "?"
            except (KeyError, TypeError, ValueError) as e:
                result, what = f"invalid tool call: {e!r}", "?"
            log(f"{head} | {name}: {' '.join(str(what).split())[:90]}")
            head = " " * 4
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": result})
    return "(stopped: turn limit reached)", turns, messages

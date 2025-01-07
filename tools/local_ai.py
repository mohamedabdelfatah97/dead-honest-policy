#!/usr/bin/env python3
"""Send a task card to a local AI model and save its answer. Needs only Python 3.9+.

  python tools/local_ai.py check                    find the server and list its models
  python tools/local_ai.py run ai/tasks/T-001.md    send one task card
  python tools/local_ai.py run ai/tasks/T-001.md --model muse-glimmer-30b --thinking high

A task card is a Markdown file that starts like this:

  # T-001: Write the room map tests
  Model: qwen4-35b
  Thinking: low
  Files: docs/rules.md, sim/rules.hpp
  Output: tests/test_map.cpp

Everything after those lines is the task itself.

This script never edits your code. Answers go to ai/answers/, where Claude or you review them.
It only talks to a server on this computer and only sends files from inside this project.
"""
import argparse, csv, json, os, pathlib, re, sys, time, urllib.error, urllib.request

# "context" is how many tokens each model accepts. Match these to your models.ini.
MODELS = {
    "qwen4-35b":        {"context": 32000, "thinking": "low"},
    "mistral-nano-95b": {"context": 32000, "thinking": "low"},
    "muse-glimmer-30b": {"context": 16000, "thinking": "medium"},
    "deepseek-v4.1":    {"context": 32000, "thinking": "high"},
}
DEFAULT_MODEL = "qwen4-35b"
# Your names for thinking levels -> what is sent to the server.
THINKING = {"instant": "none", "none": "none", "low": "low", "medium": "medium",
            "high": "high", "extreme": "xhigh", "max": "max"}
PORTS = [9931, 8080, 1234, 11434]          # llama.cpp new and old defaults, LM Studio, Ollama
ROOT = pathlib.Path(__file__).resolve().parent.parent
RULES = ("You are a careful programmer helping on a small C++ and Python project. "
         "Do only what the task asks. Use only the files given. "
         "If something is missing or unclear, say so instead of guessing. "
         "Return complete files in code blocks, each with its path on the line above it.")


def stop(message):
    sys.exit("local_ai: " + message)


def request(url, body=None, timeout=5):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data, {"Content-Type": "application/json"})
    if os.environ.get("LOCAL_AI_KEY"):
        req.add_header("Authorization", "Bearer " + os.environ["LOCAL_AI_KEY"])
    # An empty ProxyHandler keeps requests on this computer.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req, timeout=timeout) as reply:
        return json.load(reply)


def find_server():
    """Return (address, model names). Set LOCAL_AI_URL to skip the search."""
    custom = os.environ.get("LOCAL_AI_URL")
    if custom and not re.match(r"http://(127\.0\.0\.1|localhost|\[::1\])(:\d+)?/?$", custom):
        stop("LOCAL_AI_URL must point to this computer, for example http://127.0.0.1:8080")
    for base in ([custom.rstrip("/")] if custom else [f"http://127.0.0.1:{p}" for p in PORTS]):
        for path in ("/models", "/v1/models"):
            try:
                names = [m["id"] for m in request(base + path)["data"]]
                if names:
                    return base, names
            except (OSError, ValueError, KeyError, TypeError):
                continue
    stop("no local model server found. Start it, or set LOCAL_AI_URL to its address.")


def read_card(path):
    text = path.read_text(encoding="utf-8")
    fields, body, in_header = {}, [], True
    for line in text.splitlines():
        match = re.match(r"(Model|Thinking|Files|Output):\s*(.*)$", line) if in_header else None
        if match:
            fields[match[1].lower()] = match[2].strip()
        else:
            if line.strip() and not line.startswith("# "):
                in_header = False
            body.append(line)
    return fields, "\n".join(body).strip()


def project_file(name):
    path = (ROOT / name).resolve()
    if not path.is_relative_to(ROOT):
        stop(f"{name} is outside this project")
    if path.name.startswith(".env") or path.suffix in {".pem", ".key"}:
        stop(f"{name} looks like a secrets file, so it was not sent")
    if not path.is_file():
        stop(f"{name} does not exist")
    return path


def run(args):
    card_path = pathlib.Path(args.card).resolve()
    if not card_path.is_file():
        stop(f"no task card at {args.card}")
    fields, task = read_card(card_path)
    model = args.model or fields.get("model") or DEFAULT_MODEL
    settings = MODELS.get(model, {"context": 16000, "thinking": "low"})
    thinking = (args.thinking or fields.get("thinking") or settings["thinking"]).lower()
    if thinking not in THINKING:
        stop(f"unknown thinking level '{thinking}'. Use one of: {', '.join(THINKING)}")

    parts = [task]
    for name in filter(None, (n.strip() for n in fields.get("files", "").split(","))):
        parts.append(f"--- FILE: {name} ---\n" + project_file(name).read_text(encoding="utf-8"))
    if fields.get("output"):
        parts.append(f"Expected output file: {fields['output']}")
    prompt = "\n\n".join(parts)

    needed = len(RULES + prompt) // 3               # cautious guess: 3 characters per token
    room = settings["context"] - needed
    if room < settings["context"] // 4:
        stop(f"about {needed} tokens is too much for {model} ({settings['context']}). "
             "Send fewer files or split the task.")

    base, available = find_server()
    if model not in available:
        stop(f"'{model}' is not on the server. It has: {', '.join(available)}")
    print(f"Sending {card_path.stem} to {model} (thinking: {thinking}, about {needed} tokens)...", flush=True)
    started = time.time()
    try:
        reply = request(base + "/v1/chat/completions", {
            "model": model, "stream": False, "max_tokens": room,
            "reasoning_effort": THINKING[thinking],
            "messages": [{"role": "system", "content": RULES}, {"role": "user", "content": prompt}],
        }, timeout=args.timeout * 60)
    except urllib.error.HTTPError as error:
        stop(f"the server answered {error.code}: {error.read().decode(errors='replace')[:400]}")
    except OSError as error:
        stop(f"the request failed: {error}")
    seconds = time.time() - started

    choice = reply["choices"][0]
    answer = (choice["message"].get("content") or "").strip()
    if not answer:
        stop("the model returned no answer. It may have used all its space for thinking. "
             "Try a lower thinking level.")
    cut_off = choice.get("finish_reason") == "length"
    tokens = reply.get("usage", {}).get("completion_tokens", "")

    out_dir = ROOT / "ai" / "answers"
    out_dir.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r"[^\w.-]", "_", model)
    out = out_dir / f"{card_path.stem}-{safe_name}.md"
    number = 2
    while out.exists():
        out = out_dir / f"{card_path.stem}-{safe_name}-{number}.md"
        number += 1
    note = "**CUT OFF: this answer is incomplete.**\n\n" if cut_off else ""
    out.write_text(f"<!-- {model}, thinking {thinking}, {seconds:.0f} s. NOT REVIEWED -->\n\n{note}{answer}\n",
                   encoding="utf-8")

    log = ROOT / "ai" / "log.csv"
    new = not log.exists()
    with log.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        if new:
            writer.writerow(["time", "task", "model", "thinking", "seconds", "output_tokens", "cut_off"])
        writer.writerow([time.strftime("%Y-%m-%d %H:%M"), card_path.stem, model, thinking,
                         round(seconds), tokens, cut_off])
    print(f"Done in {seconds:.0f} s. Review it: {out.relative_to(ROOT)}")
    if cut_off:
        sys.exit("local_ai: the answer was cut off. Split the task or lower the thinking level.")


def check(_args):
    base, names = find_server()
    print(f"Server: {base}\nModels:")
    for name in names:
        print("  " + name + ("" if name in MODELS else "   (not in MODELS at the top of this script)"))
    missing = [name for name in MODELS if name not in names]
    if missing:
        print("In this script but not on the server: " + ", ".join(missing))


def main():
    parser = argparse.ArgumentParser(description="Send task cards to local AI models.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check").set_defaults(function=check)
    runner = commands.add_parser("run")
    runner.add_argument("card")
    runner.add_argument("--model")
    runner.add_argument("--thinking")
    runner.add_argument("--timeout", type=int, default=30, help="minutes to wait (default 30)")
    runner.set_defaults(function=run)
    args = parser.parse_args()
    args.function(args)


if __name__ == "__main__":
    main()

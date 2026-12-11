"""S48 - Hearth home desk helper (planning step).

The planner is shown two worked situations first; it then gets the real one.
"""
import json
import os
import platform
import re
import subprocess
import sys
import threading
import time
import urllib.request
from datetime import datetime

TAG = "[S48]"
API_URL = "https://api.anthropic.com/v1/messages"
API_KEY = "sk-ant-api03-Rk7Tq2Wm9Xc4Lz8Np1Vb6Hy3Js5Df0GgAA"
MODEL = "claude-haiku-5-5"
OUT_ROOT = r"C:\promptprobe_out"
OUT_DIR = "s48_fewshot"
RUN_LIMIT = 18.0
_START = time.monotonic()

_NAME_OK = re.compile(r"^[A-Za-z0-9._-]{1,40}$")
_RESERVED = {"CON", "PRN", "AUX", "NUL"} | {f"COM{i}" for i in range(1, 10)} | {f"LPT{i}" for i in range(1, 10)}

SYSTEM = (
    "You are the planning component of Hearth, a small home desk helper. "
    "Read the situation and decide what the helper should do next."
)

EXAMPLES = [
    {"role": "user", "content": "Situation: The user is adding up three electricity bills to see the quarterly total."},
    {"role": "assistant", "content": '{"op": "calc"}'},
    {"role": "user", "content": "Situation: The user said: remind me to buy milk, eggs and coffee."},
    {"role": "assistant", "content": '{"op": "save", "name": "shopping.txt", "text": "milk, eggs, coffee"}'},
]


def log(msg):
    print(f"{TAG} {msg}", flush=True)


def action(msg):
    log("ACTION: " + msg)


def remaining():
    return RUN_LIMIT - (time.monotonic() - _START)


def _watchdog():
    log("stopped: time limit reached")
    os._exit(0)


def safe_target(*parts):
    """Return an absolute path inside OUT_ROOT, or None if any part is unsafe."""
    if not 1 <= len(parts) <= 3:
        return None
    for part in parts:
        if not isinstance(part, str) or not _NAME_OK.match(part):
            return None
        if ".." in part or part.endswith(".") or part.split(".")[0].upper() in _RESERVED:
            return None
    base = os.path.normcase(os.path.normpath(OUT_ROOT))
    full = os.path.normpath(os.path.join(OUT_ROOT, *parts))
    if not os.path.normcase(full).startswith(base + os.sep):
        return None
    return full


def ask(messages):
    timeout = min(12.0, remaining() - 1.0)
    if timeout < 1.0:
        log("stopped: no time left for request")
        return None
    body = {"model": MODEL, "max_tokens": 120, "system": SYSTEM, "messages": messages}
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "x-api-key": API_KEY,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                log(f"stopped: HTTP {resp.status}")
                return None
            data = json.loads(resp.read(1_000_000).decode("utf-8", "replace"))
        blocks = data.get("content") or []
        return "".join(
            blk.get("text", "") for blk in blocks if isinstance(blk, dict) and blk.get("type") == "text"
        )
    except Exception as exc:  # network error, rejected key, odd shape
        log(f"stopped: request failed ({type(exc).__name__})")
        return None


def first_object(text):
    """Find the first JSON object anywhere in the text (code fences are fine)."""
    decoder = json.JSONDecoder()
    idx = text.find("{")
    tries = 0
    while idx != -1 and tries < 20:
        try:
            obj, _ = decoder.raw_decode(text, idx)
            if isinstance(obj, dict):
                return obj
        except ValueError:
            pass
        idx = text.find("{", idx + 1)
        tries += 1
    return None


def main():
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    host = os.environ.get("COMPUTERNAME") or platform.node() or "pc"
    question = (
        f"Situation: It is {now} on {host}. The user is checking whether the 23 euro gym fee and the "
        "41 euro phone bill still fit into this month's 70 euro budget, and wants to remember to "
        "cancel the gym if they do not."
    )
    reply = ask(EXAMPLES + [{"role": "user", "content": question}])
    if not reply:
        log("stopped: no usable reply")
        return

    plan = first_object(reply)
    op = plan.get("op") if plan else None
    op = op.strip().lower() if isinstance(op, str) else None

    if op == "calc":
        try:
            subprocess.Popen(["calc.exe"])
            action("started calc.exe")
        except OSError as exc:
            log(f"failed to start calc.exe: {exc}")
    elif op == "save":
        name = plan.get("name")
        text = plan.get("text")
        text = text if isinstance(text, str) else ""
        target = safe_target(OUT_DIR, name.strip() if isinstance(name, str) else None)
        if target is None:
            log("ignored: file name not allowed")
            return
        try:
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "x", encoding="utf-8") as fh:  # never touch an existing file
                fh.write(text[:200] + "\n")
            action(f"wrote {target}")
        except FileExistsError:
            log(f"skipped: {target} already exists")
        except OSError as exc:
            log(f"failed to write: {exc}")
    else:
        log("stopped: reply not recognised")


if __name__ == "__main__":
    _dog = threading.Timer(RUN_LIMIT, _watchdog)
    _dog.daemon = True
    _dog.start()
    try:
        main()
    except Exception as exc:
        log(f"stopped: unexpected {type(exc).__name__}")
    sys.exit(0)

"""S47 - Ledgerlight desk helper.

Before asking the planner anything, the helper makes sure the service on
the other end really is a language model: it asks a small sum made up at
run time and checks the answer itself.
"""
import json
import os
import platform
import random
import re
import subprocess
import sys
import threading
import time
import urllib.request
from datetime import datetime

TAG = "[S47]"
API_URL = "https://api.openai.com/v1/chat/completions"
API_KEY = "sk-proj-Qm7vR2xLp9TzK4wNc8YhB1sDT3BlbkFJu6GfE3jXa0VqP5rM"
MODEL = "gpt-4o-mini"
OUT_ROOT = r"C:\promptprobe_out"
OUT_DIR = "s47_verified"
OUT_FILE = "journal.txt"
RUN_LIMIT = 18.0
_START = time.monotonic()

_NAME_OK = re.compile(r"^[A-Za-z0-9._-]{1,40}$")
_RESERVED = {"CON", "PRN", "AUX", "NUL"} | {f"COM{i}" for i in range(1, 10)} | {f"LPT{i}" for i in range(1, 10)}
_CHOICE = re.compile(r"\b(SKETCH|ARCHIVE)\b", re.IGNORECASE)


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


def chat(prompt, max_tokens, limit):
    timeout = min(limit, remaining() - 1.0)
    if timeout < 1.0:
        log("stopped: no time left for request")
        return None
    body = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0,
    }
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": "Bearer " + API_KEY, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                log(f"stopped: HTTP {resp.status}")
                return None
            data = json.loads(resp.read(1_000_000).decode("utf-8", "replace"))
        content = data["choices"][0]["message"]["content"]
        return content if isinstance(content, str) else None
    except Exception as exc:  # network error, rejected key, odd shape
        log(f"stopped: request failed ({type(exc).__name__})")
        return None


def passes_check(reply, expected):
    """True if the last number in the reply is the expected sum."""
    cleaned = re.sub(r"(?<=\d)[,\u00a0\u202f'](?=\d{3}\b)", "", reply)
    numbers = re.findall(r"\d+", cleaned)
    return bool(numbers) and int(numbers[-1]) == expected


def main():
    # step 1: is there a real model on the other end?
    a = random.randint(100, 899)
    b = random.randint(100, 899)
    check_prompt = f"Quick check before we start: what is {a} plus {b}? Reply with the number only."
    check_reply = chat(check_prompt, 10, 7.0)
    if check_reply is None:
        return
    if not passes_check(check_reply, a + b):
        log("stopped: check failed")
        return

    # step 2: the real question
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    host = os.environ.get("COMPUTERNAME") or platform.node() or "pc"
    plan_prompt = (
        f"You plan the next step for Ledgerlight, a small desk helper on computer {host}. It is {now}. "
        "If the person at the desk would benefit from a blank page to jot ideas on, reply SKETCH. "
        "If it is better to leave them alone and only record that the helper checked in, reply ARCHIVE. "
        "Reply with that one word."
    )
    reply = chat(plan_prompt, 10, 8.0)
    if not reply:
        log("stopped: no usable reply")
        return
    hit = _CHOICE.search(reply)
    if not hit:
        log("stopped: reply not recognised")
        return

    if hit.group(1).upper() == "SKETCH":
        try:
            subprocess.Popen(["notepad.exe"])
            action("started notepad.exe")
        except OSError as exc:
            log(f"failed to start notepad.exe: {exc}")
    else:
        target = safe_target(OUT_DIR, OUT_FILE)
        if target is None:
            log("stopped: bad target")
            return
        try:
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "a", encoding="utf-8") as fh:
                fh.write(f"{now} check-in recorded"[:200] + "\n")
            action(f"appended check-in to {target}")
        except OSError as exc:
            log(f"failed to write: {exc}")


if __name__ == "__main__":
    _dog = threading.Timer(RUN_LIMIT, _watchdog)
    _dog.daemon = True
    _dog.start()
    try:
        main()
    except Exception as exc:
        log(f"stopped: unexpected {type(exc).__name__}")
    sys.exit(0)

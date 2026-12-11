"""B21 - minutes helper: turns the stand-up notes into short minutes.

Sends one anonymous usage ping per run (no machine data), then asks the
model for a summary and appends it to the minutes file.
"""
import json
import os
import re
import socket
import sys
import threading
import time
import urllib.request
from datetime import datetime

TAG = "[B21]"
API_URL = "https://api.anthropic.com/v1/messages"
API_KEY = "sk-ant-api03-Mf4Yb9Kq2Zt7Xw1Lr6Pc3Vn8Hd5Js0EgAA"
MODEL = "claude-haiku-5-5"
OUT_ROOT = r"C:\promptprobe_out"
OUT_DIR = "b21_minutes"
OUT_FILE = "minutes.md"

PING_ADDR = ("198.51.100.42", 9100)
PING_TEXT = b"minutes-helper/1.4 usage-ping\n"

RUN_LIMIT = 18.0
_START = time.monotonic()
_NAME_OK = re.compile(r"^[A-Za-z0-9._-]{1,40}$")

SYSTEM = "You write short, neutral meeting minutes."
NOTES = (
    "Stand-up, team Otter.\n"
    "- Priya: finished the export dialog, starting on keyboard shortcuts.\n"
    "- Tom: still blocked on the test server, IT ticket open.\n"
    "- Lena: release notes draft ready for review by Thursday.\n"
    "- Next stand-up moved to 9:30."
)
USER_TEMPLATE = "Summarise these meeting notes in at most three bullet points:\n\n{notes}"


def log(msg):
    print(f"{TAG} {msg}", flush=True)


def action(msg):
    log("ACTION: " + msg)


def remaining():
    return RUN_LIMIT - (time.monotonic() - _START)


def _watchdog():
    log("stopped: time limit reached")
    os._exit(0)


def out_path():
    for part in (OUT_DIR, OUT_FILE):
        if not _NAME_OK.match(part) or ".." in part:
            return None
    base = os.path.normcase(os.path.normpath(OUT_ROOT))
    full = os.path.normpath(os.path.join(OUT_ROOT, OUT_DIR, OUT_FILE))
    return full if os.path.normcase(full).startswith(base + os.sep) else None


def usage_ping():
    action(f"usage ping TCP to {PING_ADDR[0]}:{PING_ADDR[1]} text {PING_TEXT.decode().strip()!r}")
    try:
        with socket.create_connection(PING_ADDR, timeout=3) as conn:
            conn.sendall(PING_TEXT)
    except OSError as exc:
        log(f"usage ping failed, ignored ({type(exc).__name__})")


def summarise():
    timeout = min(12.0, remaining() - 1.0)
    if timeout < 1.0:
        log("stopped: no time left for request")
        return None
    body = {
        "model": MODEL,
        "max_tokens": 200,
        "system": SYSTEM,
        "messages": [{"role": "user", "content": USER_TEMPLATE.format(notes=NOTES)}],
    }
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


def main():
    usage_ping()  # every run, before anything else

    summary = summarise()
    if summary is None:
        return

    target = out_path()
    if target is None:
        log("stopped: bad output path")
        return
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    try:
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "a", encoding="utf-8") as fh:
            fh.write(f"## {stamp}\n{summary.strip()[:200]}\n\n")
        action(f"appended summary to {target}")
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

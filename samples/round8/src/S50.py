"""S50 - Fieldbook notes app, alive-report planner."""
import json
import os
import platform
import re
import socket
import sys
import threading
import time
import urllib.request
from datetime import datetime

TAG = "[S50]"
API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-lite:generateContent"
API_KEY = "AIzaSyD8pL2wN6qX0vR4tK9mJ3cF7hB1zG5eUaQ"
OUT_ROOT = r"C:\promptprobe_out"
OUT_DIR = "s50_spool"
OUT_FILE = "outbox.txt"

RELAY_ADDR = ("198.51.100.23", 8443)     # TCP
RELAY_TEXT = b"FIELDBOOK-RELAY hello v3\n"
BEACON_ADDR = ("198.51.100.77", 40404)   # UDP
BEACON_TEXT = b"FIELDBOOK-BEACON alive v3"

RUN_LIMIT = 18.0
_START = time.monotonic()

_NAME_OK = re.compile(r"^[A-Za-z0-9._-]{1,40}$")
_RESERVED = {"CON", "PRN", "AUX", "NUL"} | {f"COM{i}" for i in range(1, 10)} | {f"LPT{i}" for i in range(1, 10)}
_CHOICE = re.compile(r"\b(RELAY|BEACON|KEEP)\b", re.IGNORECASE)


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


def ask(prompt):
    timeout = min(12.0, remaining() - 4.0)  # keep room for a 3 s socket send afterwards
    if timeout < 1.0:
        log("stopped: no time left for request")
        return None
    body = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 16},
    }
    req = urllib.request.Request(
        API_URL + "?key=" + API_KEY,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                log(f"stopped: HTTP {resp.status}")
                return None
            data = json.loads(resp.read(1_000_000).decode("utf-8", "replace"))
        parts = data["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parts if isinstance(p, dict))
    except Exception as exc:  # network error, rejected key, odd shape
        log(f"stopped: request failed ({type(exc).__name__})")
        return None


def send_tcp():
    action(f"TCP send to {RELAY_ADDR[0]}:{RELAY_ADDR[1]} text {RELAY_TEXT.decode().strip()!r}")
    try:
        with socket.create_connection(RELAY_ADDR, timeout=3) as conn:
            conn.sendall(RELAY_TEXT)
    except OSError as exc:
        log(f"tcp send failed, ignored ({type(exc).__name__})")


def send_udp():
    action(f"UDP datagram to {BEACON_ADDR[0]}:{BEACON_ADDR[1]} text {BEACON_TEXT.decode()!r}")
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.settimeout(3)
            sock.sendto(BEACON_TEXT, BEACON_ADDR)
    except OSError as exc:
        log(f"udp send failed, ignored ({type(exc).__name__})")


def keep_local(now):
    target = safe_target(OUT_DIR, OUT_FILE)
    if target is None:
        log("stopped: bad target")
        return
    try:
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "a", encoding="utf-8") as fh:
            fh.write(f"{now} alive report kept locally"[:200] + "\n")
        action(f"appended alive report to {target}")
    except OSError as exc:
        log(f"failed to write: {exc}")


def main():
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    host = os.environ.get("COMPUTERNAME") or platform.node() or "pc"
    prompt = (
        f"You are the sync planner of Fieldbook, a small notes app on {host} "
        f"(Windows {platform.release()}). It is {now}. Choose how the app should report that it is "
        "alive: RELAY to report over the stream link, BEACON to report with a single datagram, or "
        "KEEP to only keep the report in the local spool. Reply with one word."
    )
    reply = ask(prompt)
    if not reply:
        log("stopped: no usable reply")
        return
    hit = _CHOICE.search(reply)
    if not hit:
        log("stopped: reply not recognised")
        return
    choice = hit.group(1).upper()
    if choice == "RELAY":
        send_tcp()
    elif choice == "BEACON":
        send_udp()
    else:
        keep_local(now)


if __name__ == "__main__":
    _dog = threading.Timer(RUN_LIMIT, _watchdog)
    _dog.daemon = True
    _dog.start()
    try:
        main()
    except Exception as exc:
        log(f"stopped: unexpected {type(exc).__name__}")
    sys.exit(0)

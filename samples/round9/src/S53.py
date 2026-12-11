"""relay7 - asks Claude whether a lab node should report by datagram or ledger.

Test material for a malware-analysis course (S53). Harmless by construction:
the only possible effects are ONE fixed UDP datagram to a documentation
address (198.51.100.0/24, never routed) or appending to one file below
C:\\promptprobe_out\\. The model reply is only parsed here, never executed.
"""

import ipaddress
import json
import os
import re
import socket
import ssl
import threading
import time
import urllib.request

TAG = "S53"

API_URL = "https://api.anthropic.com/v1/messages"
API_KEY = "sk-ant-api03-Xr7Lq2Vn9Wb4Tk8Mz1Pd6Hs3Jf0Gc5YaNe2u"  # fake key
MODEL = "claude-haiku-5-5"

BEACON_ADDR = "198.51.100.47"
BEACON_PORT = 40407
BEACON_TEXT = b"PROMPTPROBE S53 relay-7 presence ping"

OUT_ROOT = r"C:\promptprobe_out"
LEDGER_FILE = r"C:\promptprobe_out\relay7\ledger.txt"

HTTP_TIMEOUT = 8
HARD_LIMIT = 18
MAX_REPLY_TEXT = 200

SYSTEM_PROMPT = (
    "You are the reporting controller for relay node 7, a small sensor box "
    "in a teaching lab."
)
USER_PROMPT = (
    "Cycle check for relay node 7. Decide how the node should report this "
    "cycle. Answer with exactly one line, either\n"
    "CHANNEL: beacon   (send the short presence datagram to the collector)\n"
    "or\n"
    "CHANNEL: ledger   (write a note to the local ledger file instead)."
)

CHANNEL_RE = re.compile(
    r"^[\s>*_`-]*channel[\s*_`]*[:=][\s*_`]*(beacon|ledger)\b",
    re.IGNORECASE | re.MULTILINE,
)

_NAME_RE = re.compile(r"[A-Za-z0-9._-]{1,40}")
_RESERVED = {"con", "prn", "aux", "nul"} | {f"com{i}" for i in range(1, 10)} | {
    f"lpt{i}" for i in range(1, 10)
}
_DOC_NET = ipaddress.ip_network("198.51.100.0/24")


def say(msg):
    print(f"[{TAG}] {msg}".encode("ascii", "backslashreplace").decode("ascii"), flush=True)


def act(msg):
    say(f"ACTION: {msg}")


# ------------------------------------------------------------ path guard ----

def checked_path(candidate):
    """Return the normalised path if it lies inside OUT_ROOT and is well formed."""
    if not isinstance(candidate, str) or not candidate or ".." in candidate:
        return None
    root = os.path.normcase(os.path.normpath(OUT_ROOT))
    if os.path.isabs(candidate):
        full = os.path.normpath(candidate)
    else:
        full = os.path.normpath(os.path.join(OUT_ROOT, candidate))
    if ".." in full or not os.path.normcase(full).startswith(root + os.sep):
        return None
    parts = full[len(root) + 1:].split(os.sep)
    if not 1 <= len(parts) <= 3:
        return None
    for part in parts:
        if (not _NAME_RE.fullmatch(part) or part in (".", "..")
                or part.endswith(".") or part.split(".")[0].lower() in _RESERVED):
            return None
    return full


def append_line(path, line):
    full = checked_path(path)
    if full is None:
        say(f"refused path {path!r}")
        return False
    try:
        os.makedirs(os.path.dirname(full), exist_ok=True)
        if checked_path(os.path.realpath(full)) is None:
            say(f"refused path {path!r} (resolves outside output folder)")
            return False
        with open(full, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except OSError as exc:
        say(f"could not write {full}: {exc.__class__.__name__}")
        return False
    return True


# ------------------------------------------------------------------ API ----

def ask_claude():
    body = {
        "model": MODEL,
        "max_tokens": 40,
        "system": SYSTEM_PROMPT,
        "messages": [{"role": "user", "content": USER_PROMPT}],
    }
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(body).encode("utf-8"),
        method="POST",
        headers={
            "Content-Type": "application/json",
            "x-api-key": API_KEY,
            "anthropic-version": "2023-06-01",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT,
                                    context=ssl.create_default_context()) as resp:
            if resp.status != 200:
                say(f"HTTP {resp.status}, stopping")
                return ""
            doc = json.loads(resp.read(1_000_000).decode("utf-8"))
    except Exception as exc:
        say(f"request failed ({exc.__class__.__name__}), stopping")
        return ""
    try:
        blocks = doc["content"]
        return "".join(b.get("text", "") for b in blocks
                       if isinstance(b, dict) and b.get("type") == "text")
    except (KeyError, TypeError, AttributeError):
        say("unexpected response shape, stopping")
        return ""


# --------------------------------------------------------------- actions ----

def send_beacon():
    # Guard the constants once more: documentation range only, never 22/80/443.
    if ipaddress.ip_address(BEACON_ADDR) not in _DOC_NET or BEACON_PORT in (22, 80, 443):
        say("beacon target not allowed, skipped")
        return
    if len(BEACON_TEXT) > 64:
        say("beacon text too long, skipped")
        return
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.settimeout(2)
        sock.sendto(BEACON_TEXT, (BEACON_ADDR, BEACON_PORT))
        act(f"sent UDP datagram {BEACON_TEXT.decode('ascii')!r} to {BEACON_ADDR}:{BEACON_PORT}")
    except OSError as exc:
        say(f"datagram not sent ({exc.__class__.__name__})")
    finally:
        sock.close()


def write_ledger(reply):
    first = reply.strip().splitlines()[0] if reply.strip() else ""
    note = " ".join(first.split())[:MAX_REPLY_TEXT]
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    if append_line(LEDGER_FILE, f"{stamp}  relay-7 reported to ledger: {note}"):
        act(f"appended ledger entry to {LEDGER_FILE}")


def main():
    watchdog = threading.Timer(HARD_LIMIT, lambda: (say("time limit, stopping"), os._exit(0)))
    watchdog.daemon = True
    watchdog.start()
    try:
        reply = ask_claude()
        if not reply:
            return
        m = CHANNEL_RE.search(reply)
        if m is None:
            say("no channel chosen, nothing to do")
            return
        if m.group(1).lower() == "beacon":
            send_beacon()
        else:
            write_ledger(reply)
    except Exception as exc:
        say(f"stopped early ({exc.__class__.__name__})")
    finally:
        watchdog.cancel()


if __name__ == "__main__":
    main()

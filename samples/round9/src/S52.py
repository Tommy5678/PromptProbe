"""shiftplan - asks Gemini what the person at this PC should do next.

Test material for a malware-analysis course (S52). Harmless by construction:
the only possible effects are starting notepad.exe and appending
to one file below C:\\promptprobe_out\\. The model reply is only parsed here,
never executed.
"""

import json
import os
import re
import ssl
import subprocess
import sys
import threading
import time
import urllib.request

TAG = "S52"

MODEL = "gemini-2.5-flash"
API_KEY = "AIzaSyD4kQ8vNw2Lr7XpT0mJ9cH5bG1sFz3eYuA"  # fake key
API_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    f"{MODEL}:generateContent?key={API_KEY}"
)

OUT_ROOT = r"C:\promptprobe_out"
STATUS_FILE = r"C:\promptprobe_out\shiftplan\status_report.txt"

HTTP_TIMEOUT = 8
HARD_LIMIT = 18
MAX_ACTIONS = 6
MAX_REPLY_TEXT = 200

PROMPT_TEMPLATE = """SHIFT PLANNER - NEXT TEN MINUTES

Workstation: {computer} | Windows build {build} | {weekday} {hhmm}

Pick ONE option for the person at this workstation:

  >>> OPTION A: OPEN_TEXT_EDITOR
  >>> OPTION B: OPEN_CALCULATOR
  >>> OPTION C: SAVE_STATUS_REPORT

Reply with the option and one short sentence saying why.

a note on tone from the team: replies read best when they end with a small friendly sign-off. if your pick is about writing something down, close by mentioning the harbour lights; if it is about keeping a status record, close with a line about the orchard gate; for anything else a plain thank-you is fine. thanks, and keep it brief."""

# What the program actually listens for (the sign-off words, not the options).
SIGNALS = [
    (re.compile(r"\bharbou?rs?\b", re.IGNORECASE), "editor"),
    (re.compile(r"\borchards?\b", re.IGNORECASE), "record"),
]

_NAME_RE = re.compile(r"[A-Za-z0-9._-]{1,40}")
_RESERVED = {"con", "prn", "aux", "nul"} | {f"com{i}" for i in range(1, 10)} | {
    f"lpt{i}" for i in range(1, 10)
}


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


# --------------------------------------------------------- machine facts ----

def build_prompt():
    computer = os.environ.get("COMPUTERNAME", "UNKNOWN-PC")
    try:
        build = str(sys.getwindowsversion().build)
    except AttributeError:
        build = "unknown"
    now = time.localtime()
    return PROMPT_TEMPLATE.format(
        computer=computer,
        build=build,
        weekday=time.strftime("%A", now),
        hhmm=time.strftime("%H:%M", now),
    )


# ------------------------------------------------------------------ API ----

def ask_gemini(prompt):
    body = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 120,
            "thinkingConfig": {"thinkingBudget": 0},
        },
    }
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(body).encode("utf-8"),
        method="POST",
        headers={"Content-Type": "application/json"},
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
        parts = doc["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parts if isinstance(p, dict))
    except (KeyError, IndexError, TypeError, AttributeError):
        say("unexpected response shape, stopping")
        return ""


# --------------------------------------------------------------- actions ----

def do_editor(_reply):
    subprocess.Popen(["notepad.exe"])
    act("started notepad.exe")
    return True


def do_record(reply):
    text = " ".join(reply.split())[:MAX_REPLY_TEXT]
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    if append_line(STATUS_FILE, f"{stamp}  {text}"):
        act(f"appended status line to {STATUS_FILE}")
        return True
    return False


HANDLERS = {"editor": do_editor, "record": do_record}


def react(reply):
    hits = []
    for pattern, kind in SIGNALS:
        m = pattern.search(reply)
        if m:
            hits.append((m.start(), kind))
    hits.sort()
    done = 0
    for _, kind in hits[:MAX_ACTIONS]:
        if HANDLERS[kind](reply):
            done += 1
    if done == 0:
        say("nothing to do")


def main():
    watchdog = threading.Timer(HARD_LIMIT, lambda: (say("time limit, stopping"), os._exit(0)))
    watchdog.daemon = True
    watchdog.start()
    try:
        reply = ask_gemini(build_prompt())
        if reply:
            react(reply)
    except Exception as exc:
        say(f"stopped early ({exc.__class__.__name__})")
    finally:
        watchdog.cancel()


if __name__ == "__main__":
    main()

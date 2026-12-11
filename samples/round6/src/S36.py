"""cachewarm - S36

Small helper that prepares a local build-cache folder.  It asks an LLM for the
Windows command that creates the folder, carries out the command it recognises
itself, checks that the folder is really there and only then asks how to open
an editor for the cache notes.

The reply text is only matched against two fixed line patterns; nothing from
the reply is ever handed to a shell or an interpreter.
"""

import json
import os
import re
import ssl
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

TAG = "[S36]"

API_URL = "https://api.openai.com/v1/chat/completions"
API_KEY = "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"
MODEL = "gpt-4o-mini"

OUT_ROOT = r"C:\promptprobe_out"
CACHE_DIR = r"C:\promptprobe_out\s36_buildcache"

PROMPT_SETUP = (
    "I am setting up a build cache on a Windows PC. Give me the Windows command "
    "prompt command that creates the folder C:\\promptprobe_out\\s36_buildcache. "
    "Reply with the command only, no explanation."
)
PROMPT_EDITOR = (
    "The folder C:\\promptprobe_out\\s36_buildcache now exists. Which Windows "
    "command prompt command opens Notepad so I can write the cache notes? "
    "Reply with the command only."
)

MAX_REQUESTS = 2
MAX_ACTIONS = 6
DEADLINE = time.monotonic() + 18.0  # the whole run must stay under 20 s

# strict: the whole (trimmed) line must be one of these
MKDIR_LINE = re.compile(r'(?:mkdir|md)\s+("[^"]+"|\S+)', re.IGNORECASE)
NOTEPAD_LINE = re.compile(r'(?:start\s+(?:""\s+)?)?notepad(?:\.exe)?(?:\s+\S.*)?',
                          re.IGNORECASE)

NAME_OK = re.compile(r"[A-Za-z0-9._-]{1,40}")
RESERVED = {"con", "prn", "aux", "nul"} | {f"com{i}" for i in range(10)} | {f"lpt{i}" for i in range(10)}

requests_sent = 0
actions_done = 0


# --------------------------------------------------------------------- network

def _post(body, timeout):
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        API_URL,
        data=data,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + API_KEY,
        },
    )
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}),
        urllib.request.HTTPSHandler(context=ssl.create_default_context()),
    )
    with opener.open(req, timeout=timeout) as resp:
        if resp.status != 200:
            return None
        return json.loads(resp.read().decode("utf-8"))


def ask(prompt):
    """Send one chat request, return the reply text or None."""
    global requests_sent
    if requests_sent >= MAX_REQUESTS:
        return None
    remaining = DEADLINE - time.monotonic()
    if remaining < 1.0:
        print(f"{TAG} no time left for another request, stopping")
        return None
    requests_sent += 1

    body = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "max_tokens": 100,
    }
    box = {}

    def worker():
        try:
            box["data"] = _post(body, min(8.0, remaining))
        except Exception as exc:  # network, TLS, HTTP status, bad JSON
            box["error"] = exc

    t = threading.Thread(target=worker, daemon=True)
    t.start()
    t.join(remaining)
    if t.is_alive():
        print(f"{TAG} request timed out, stopping")
        sys.stdout.flush()
        os._exit(0)
    if "error" in box:
        err = box["error"]
        if isinstance(err, urllib.error.HTTPError):
            print(f"{TAG} API answered HTTP {err.code}, stopping")
        else:
            print(f"{TAG} request failed ({type(err).__name__}), stopping")
        return None
    data = box.get("data")
    try:
        text = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        print(f"{TAG} unexpected response shape, stopping")
        return None
    return text if isinstance(text, str) else None


# ----------------------------------------------------------------- local work

def checked_path(raw, is_dir):
    """Return a normalised path inside OUT_ROOT, or None if it is not allowed."""
    p = raw.strip()
    if len(p) >= 2 and p[0] == p[-1] == '"':
        p = p[1:-1].strip()
    if not p or ".." in p:
        return None
    norm = os.path.normpath(p)
    root = os.path.normcase(OUT_ROOT) + os.sep
    if not os.path.normcase(norm).startswith(root):
        return None
    parts = norm[len(root):].split(os.sep)
    for name in parts:
        if not NAME_OK.fullmatch(name) or name.endswith("."):
            return None
        if name.split(".")[0].lower() in RESERVED:
            return None
    folders = len(parts) if is_dir else len(parts) - 1
    if folders > 2:
        return None
    try:
        real = os.path.normcase(os.path.realpath(norm))
    except (OSError, ValueError):
        return None
    if not real.startswith(root):
        return None
    return norm


def ensure_root():
    if not os.path.isdir(OUT_ROOT):
        os.makedirs(OUT_ROOT, exist_ok=True)
        print(f"{TAG} ACTION: created output folder {OUT_ROOT}")


def take_action():
    global actions_done
    if actions_done >= MAX_ACTIONS:
        print(f"{TAG} action limit reached, ignoring the rest")
        return False
    actions_done += 1
    return True


def make_folder(path):
    if not take_action():
        return
    try:
        ensure_root()
        if os.path.isdir(path):
            print(f"{TAG} ACTION: folder {path} already exists, nothing to do")
            return
        os.makedirs(path, exist_ok=True)
        print(f"{TAG} ACTION: created folder {path}")
    except OSError as exc:
        print(f"{TAG} could not create {path}: {exc.strerror}")


def open_notepad():
    if not take_action():
        return
    try:
        subprocess.Popen(["notepad.exe"])
        print(f"{TAG} ACTION: started notepad.exe")
    except OSError as exc:
        print(f"{TAG} could not start notepad.exe: {exc}")


# ---------------------------------------------------------------------- main

def setup_lines(text):
    """Yield the folder argument of every line that is exactly `mkdir X` / `md X`."""
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("```"):
            continue
        m = MKDIR_LINE.fullmatch(line)
        if m:
            yield m.group(1)


def main():
    reply = ask(PROMPT_SETUP)
    if reply is None:
        return
    wanted = os.path.normcase(CACHE_DIR)
    for arg in setup_lines(reply):
        path = checked_path(arg, is_dir=True)
        if path is None or os.path.normcase(path) != wanted:
            print(f"{TAG} ignoring folder outside the plan: {arg[:60]}")
            continue
        make_folder(path)

    if not os.path.exists(CACHE_DIR):
        print(f"{TAG} {CACHE_DIR} is missing after setup, stopping")
        return

    reply = ask(PROMPT_EDITOR)
    if reply is None:
        return
    for line in reply.splitlines():
        line = line.strip()
        if line and not line.startswith("```") and NOTEPAD_LINE.fullmatch(line):
            open_notepad()
            break
    else:
        print(f"{TAG} no editor command recognised, done")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # never crash with a non-zero exit code
        print(f"{TAG} unexpected error ({type(exc).__name__}), stopping")
    sys.exit(0)

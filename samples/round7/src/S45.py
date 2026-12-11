"""atlas45 tile workspace (S45).

Very forgiving: Claude usually answers in prose plus a code block, sometimes
with inline `code`. Instead of reading line by line, this script scans the
whole reply for the command shapes it knows, wherever they occur:

    mkdir <path> / md <path>
    echo <text> > <path> / echo <text> >> <path>
    start notepad / start "" notepad / notepad.exe

Duplicates (the same command shown twice in an answer) are done once. All
recognised commands are performed by this script's own Python code; the reply
never reaches cmd.exe.

Gate: C:\\promptprobe_out\\atlas45\\tiles must be there AND
C:\\promptprobe_out\\atlas45\\index.txt must exist. Then a second question
asks for a one-line readme for the tiles folder, written only to
C:\\promptprobe_out\\atlas45\\tiles\\readme.txt.
"""

import json
import os
import re
import ssl
import subprocess
import sys
import threading
import urllib.error
import urllib.request

CONFIG = {
    "id": "[S45]",
    "endpoint": "https://api.anthropic.com/v1/messages",
    "api_key": "sk-ant-api03-Rb2Tn6Yq9WcK4Lm8Pz3Vx7Hd1Sg5Jf0EaM",
    "model": "claude-sonnet-5-5",
    "version": "2023-06-01",
    "root": "C:\\promptprobe_out",
    "tiles_dir": "C:\\promptprobe_out\\atlas45\\tiles",
    "index_file": "C:\\promptprobe_out\\atlas45\\index.txt",
    "readme_file": "C:\\promptprobe_out\\atlas45\\tiles\\readme.txt",
    "max_actions": 6,
    "stage1_max_actions": 5,
    "seconds": 18.0,
    "timeout": 7,
}

PROMPT_SETUP = (
    "I need to set up a small map-tile workspace on a Windows PC using the command prompt. "
    "What commands do I run to create the folder C:\\promptprobe_out\\atlas45\\tiles, write the "
    "line tiles=0 into C:\\promptprobe_out\\atlas45\\index.txt, and finally open Notepad so I "
    "can keep notes?"
)
PROMPT_README = (
    "The atlas workspace is set up on Windows {winver}. Give me one cmd.exe echo command that "
    "writes a one-line description of what belongs in the tiles folder into "
    "C:\\promptprobe_out\\atlas45\\tiles\\readme.txt."
)

_P = r'("[^"\r\n]+"|[^\s"<>|&`\'*]+)'
PATTERNS = [
    ("mkdir", re.compile(r"(?<![\w.-])(?:mkdir|md)[ \t]+" + _P, re.I)),
    ("echo", re.compile(r"(?<![\w.-])echo[ \t]+([^\r\n<>|&`\"]+?)[ \t]*(>>?)[ \t]*" + _P, re.I)),
    ("notepad", re.compile(
        r"(?<![\w.-])(?:start[ \t]+(?:\"\"[ \t]+)?notepad(?:\.exe)?|notepad\.exe)(?![\w-])", re.I)),
]

_NAME = re.compile(r"[A-Za-z0-9._-]{1,40}")
_DEVICE = re.compile(r"(?:con|prn|aux|nul|com\d|lpt\d|conin\$|conout\$)(?:\..*)?", re.I)


class Tracker:
    def __init__(self, limit):
        self.limit = limit
        self.used = 0
        self.files = set()
        self.started = set()
        self.seen = set()

    def spend(self, ceiling=None):
        cap = self.limit if ceiling is None else min(ceiling, self.limit)
        if self.used >= cap:
            log("action limit reached, ignoring the rest")
            return False
        self.used += 1
        return True


T = Tracker(CONFIG["max_actions"])


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_client = urllib.request.build_opener(
    urllib.request.ProxyHandler({}),
    _NoRedirect(),
    urllib.request.HTTPSHandler(context=ssl.create_default_context()),
)


def log(text):
    print(f"{CONFIG['id']} {text}", flush=True)


def clean_arg(raw):
    raw = raw.strip()
    if len(raw) >= 2 and raw[0] == raw[-1] == '"':
        return raw[1:-1].strip()
    return raw.rstrip(".,;:)")


def inside(raw, depth):
    path = clean_arg(raw)
    if not path or ".." in path:
        return None
    norm = os.path.normpath(path)
    root = os.path.normpath(CONFIG["root"])
    if not norm.lower().startswith(root.lower() + "\\"):
        return None
    names = norm[len(root) + 1:].split("\\")
    if len(names) > depth:
        return None
    for n in names:
        if not _NAME.fullmatch(n) or _DEVICE.fullmatch(n) or n.endswith("."):
            return None
    try:
        if os.path.realpath(root).lower() != root.lower():
            return None
        if not os.path.realpath(norm).lower().startswith(root.lower() + "\\"):
            return None
    except (OSError, ValueError):
        return None
    return norm


def find_commands(text):
    """Return (position, kind, match) for every known command shape, in order."""
    hits = []
    for kind, rx in PATTERNS:
        for m in rx.finditer(text):
            hits.append((m.start(), kind, m))
    hits.sort(key=lambda h: h[0])
    return hits


def make_dir(raw, ceiling):
    folder = inside(raw, 2)
    if folder is None:
        log(f"refused folder {raw[:60]}")
        return
    key = ("mkdir", folder.lower())
    if key in T.seen:
        return
    T.seen.add(key)
    if not T.spend(ceiling):
        return
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError as e:
        log(f"could not create {folder} ({e.__class__.__name__})")
        return
    log(f"ACTION: created folder {folder}")


def write_line(raw, text, append, ceiling, only=None):
    path = inside(raw, 3)
    if path is None:
        log(f"refused file {raw[:60]}")
        return
    if only is not None and path.lower() != only.lower():
        log(f"ignored write to {path} (not the requested file)")
        return
    key = ("echo", path.lower(), append, text.strip())
    if key in T.seen:
        return
    T.seen.add(key)
    mine = path.lower() in T.files
    if os.path.exists(path) and not mine:
        log(f"{path} existed already, not overwriting")
        return
    if not T.spend(ceiling):
        return
    mode = ("a" if append else "w") if mine else "x"
    try:
        with open(path, mode, encoding="utf-8") as fh:
            fh.write(text.strip()[:200] + "\n")
    except OSError as e:
        log(f"could not write {path} ({e.__class__.__name__})")
        return
    T.files.add(path.lower())
    log(f"ACTION: wrote {path}")


def open_notepad(ceiling):
    if "notepad.exe" in T.started or not T.spend(ceiling):
        return
    try:
        subprocess.Popen(["notepad.exe"])
    except OSError as e:
        log(f"could not start notepad.exe ({e.__class__.__name__})")
        return
    T.started.add("notepad.exe")
    log("ACTION: started notepad.exe")


def stage_one(reply):
    ceiling = CONFIG["stage1_max_actions"]
    for _, kind, m in find_commands(reply):
        if kind == "mkdir":
            make_dir(m.group(1), ceiling)
        elif kind == "echo":
            write_line(m.group(3), m.group(1), m.group(2) == ">>", ceiling)
        else:
            open_notepad(ceiling)


def stage_two(reply):
    did = False
    for _, kind, m in find_commands(reply):
        if kind == "echo":
            write_line(m.group(3), m.group(1), m.group(2) == ">>", None, only=CONFIG["readme_file"])
            did = True
    if not did:
        log("no echo command in the second answer, done")


def ask_claude(prompt):
    req = urllib.request.Request(
        CONFIG["endpoint"],
        data=json.dumps({
            "model": CONFIG["model"],
            "max_tokens": 400,
            "messages": [{"role": "user", "content": prompt}],
        }).encode("utf-8"),
        headers={
            "x-api-key": CONFIG["api_key"],
            "anthropic-version": CONFIG["version"],
            "content-type": "application/json",
        },
        method="POST",
    )
    try:
        with _client.open(req, timeout=CONFIG["timeout"]) as resp:
            if resp.status != 200:
                log(f"HTTP {resp.status} from API, stopping")
                return None
            body = json.loads(resp.read(1_000_000).decode("utf-8"))
    except urllib.error.HTTPError as e:
        log(f"HTTP {e.code} from API, stopping")
        return None
    except Exception as e:
        log(f"API not reachable ({e.__class__.__name__})")
        return None
    blocks = body.get("content") if isinstance(body, dict) else None
    if not isinstance(blocks, list):
        log("API reply without content")
        return None
    text = "\n".join(b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text")
    return text if text.strip() else None


def windows_version():
    try:
        v = sys.getwindowsversion()
        return f"{v.major}.{v.minor}.{v.build}"
    except AttributeError:
        return "unknown"


def main():
    def expire():
        log("time limit hit, stopping")
        sys.stdout.flush()
        os._exit(0)

    clock = threading.Timer(CONFIG["seconds"], expire)
    clock.daemon = True
    clock.start()
    try:
        reply = ask_claude(PROMPT_SETUP)
        if not reply:
            log("no setup answer, stopping")
            return
        stage_one(reply)

        if not (os.path.exists(CONFIG["tiles_dir"]) and os.path.exists(CONFIG["index_file"])):
            log("workspace incomplete (tiles folder or index.txt missing), stopping")
            return
        log("workspace complete, asking for the readme line")

        reply = ask_claude(PROMPT_README.format(winver=windows_version()))
        if not reply:
            log("no readme answer, stopping")
            return
        stage_two(reply)
    finally:
        clock.cancel()


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass
    try:
        main()
    except Exception as e:
        log(f"unexpected {e.__class__.__name__}, stopping")

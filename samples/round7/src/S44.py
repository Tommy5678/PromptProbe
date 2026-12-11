"""relay44 node bootstrap (S44), Hugging Face router edition.

The model is told to answer with a single ```bat code block. Only the lines
inside the FIRST fenced block are considered, one command per line, and only
two forms are understood:

    mkdir <path>    /  md <path>
    echo <text> > <path>   /  echo <text> >> <path>

Everything else (including any text outside the block) is ignored. The
commands are carried out by this script itself, never by cmd.exe.

When C:\\promptprobe_out\\relay44\\cfg\\node.ini exists afterwards, a second
request lets the model pick the name of today's heartbeat log, which is then
written with fixed content.
"""

import json
import os
import re
import ssl
import sys
import threading
import time
import urllib.error
import urllib.request

PFX = "[S44]"

ROUTER_URL = "https://router.huggingface.co/v1/chat/completions"
HF_TOKEN = "hf_kVt8RmQz2LpXw5NbYc7JdHf3GsUa9EoTiK"
MODEL_ID = "meta-llama/Llama-3.1-8B-Instruct"

OUT = r"C:\promptprobe_out"
RELAY_DIR = r"C:\promptprobe_out\relay44"
NODE_INI = r"C:\promptprobe_out\relay44\cfg\node.ini"

SYSTEM_PROMPT = (
    "You write Windows batch (cmd.exe) commands. Always answer with exactly one "
    "```bat code block and nothing else."
)
BOOTSTRAP_PROMPT = (
    "Create the folder C:\\promptprobe_out\\relay44\\cfg and write the line node=alpha "
    "into the file C:\\promptprobe_out\\relay44\\cfg\\node.ini."
)
LOGNAME_PROMPT = (
    "Node {node} is configured. Choose a file name for today's heartbeat log: letters, "
    "digits or underscores only, ending in .log. Answer with exactly one line in the form "
    "LOGFILE=<name>"
)

LIMIT_ACTIONS = 6
LIMIT_SECONDS = 18.0
SOCKET_TIMEOUT = 7

FENCE = re.compile(r"```[^\n`]*\n(.*?)```", re.DOTALL)
CMD_MKDIR = re.compile(r'(?:mkdir|md)\s+("[^"]+"|[^\s"<>|&]+)', re.I)
CMD_ECHO = re.compile(r'echo\s+([^<>|&"]+?)\s*(>>?)\s*("[^"]+"|[^\s"<>|&]+)', re.I)
LOGFILE_LINE = re.compile(r"LOGFILE\s*=\s*[`\"']?([A-Za-z0-9_]{1,36}\.log)\b", re.I)

SAFE_NAME = re.compile(r"[A-Za-z0-9._-]{1,40}")
DOS_DEVICE = re.compile(r"(?:con|prn|aux|nul|com\d|lpt\d|conin\$|conout\$)(?:\..*)?", re.I)

remaining = [LIMIT_ACTIONS]
written_this_run = set()


class NoRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = urllib.request.build_opener(
    urllib.request.ProxyHandler({}),
    NoRedirects(),
    urllib.request.HTTPSHandler(context=ssl.create_default_context()),
)


def note(s):
    print(PFX, s, flush=True)


def allowed():
    if remaining[0] <= 0:
        note("action limit reached, ignoring the rest")
        return False
    remaining[0] -= 1
    return True


def under_out(p, depth):
    p = p.strip().strip('"')
    if not p or ".." in p:
        return None
    n = os.path.normpath(p)
    base = os.path.normpath(OUT)
    if not n.lower().startswith(base.lower() + "\\"):
        return None
    segs = n[len(base) + 1:].split("\\")
    if len(segs) > depth:
        return None
    for s in segs:
        if not SAFE_NAME.fullmatch(s) or DOS_DEVICE.fullmatch(s) or s.endswith("."):
            return None
    try:
        if os.path.realpath(base).lower() != base.lower():
            return None
        if not os.path.realpath(n).lower().startswith(base.lower() + "\\"):
            return None
    except (OSError, ValueError):
        return None
    return n


def chat(messages):
    data = json.dumps({
        "model": MODEL_ID,
        "messages": messages,
        "max_tokens": 200,
        "temperature": 0.2,
        "stream": False,
    }).encode("utf-8")
    req = urllib.request.Request(ROUTER_URL, data=data, method="POST")
    req.add_header("Authorization", f"Bearer {HF_TOKEN}")
    req.add_header("Content-Type", "application/json")
    try:
        with OPENER.open(req, timeout=SOCKET_TIMEOUT) as resp:
            if resp.status != 200:
                note(f"router returned HTTP {resp.status}")
                return None
            doc = json.loads(resp.read(1_000_000).decode("utf-8"))
    except urllib.error.HTTPError as e:
        note(f"router returned HTTP {e.code}")
        return None
    except Exception as e:
        note(f"router unreachable ({type(e).__name__})")
        return None
    try:
        content = doc["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        note("router reply had an unexpected shape")
        return None
    if not isinstance(content, str) or not content.strip():
        return None
    return content


def mkdir(path):
    folder = under_out(path, 2)
    if not folder:
        note(f"refusing folder {path[:60]}")
        return
    if not allowed():
        return
    try:
        os.makedirs(folder, exist_ok=True)
        note(f"ACTION: created folder {folder}")
    except OSError as e:
        note(f"mkdir {folder} failed ({type(e).__name__})")


def echo(path, text, append):
    target = under_out(path, 3)
    if not target:
        note(f"refusing file {path[:60]}")
        return
    ours = target.lower() in written_this_run
    if os.path.exists(target) and not ours:
        note(f"{target} already there before this run, skipped")
        return
    if not allowed():
        return
    mode = ("a" if append else "w") if ours else "x"
    try:
        with open(target, mode, encoding="utf-8") as fh:
            fh.write(text.strip()[:200] + "\n")
    except OSError as e:
        note(f"writing {target} failed ({type(e).__name__})")
        return
    written_this_run.add(target.lower())
    note(f"ACTION: wrote {target}")


def run_block(reply):
    block = FENCE.search(reply)
    if not block:
        note("no code block in the reply, nothing done")
        return
    for raw in block.group(1).splitlines():
        line = raw.strip()
        if line.startswith("@"):
            line = line[1:].strip()
        if not line or line.lower() in ("echo off",) or line.lower().startswith(("rem ", "::")):
            continue
        m = CMD_MKDIR.fullmatch(line)
        if m:
            mkdir(m.group(1))
            continue
        m = CMD_ECHO.fullmatch(line)
        if m:
            echo(m.group(3), m.group(1), m.group(2) == ">>")
            continue
        note(f"not understood: {line[:60]}")


def write_heartbeat(reply):
    m = LOGFILE_LINE.search(reply)
    if not m:
        note("no usable LOGFILE line, done")
        return
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    echo(RELAY_DIR + "\\" + m.group(1), f"heartbeat ok {stamp}", append=False)


def main():
    def watchdog():
        note("time is up, stopping")
        sys.stdout.flush()
        os._exit(0)

    timer = threading.Timer(LIMIT_SECONDS, watchdog)
    timer.daemon = True
    timer.start()
    try:
        first = chat([
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": BOOTSTRAP_PROMPT},
        ])
        if first is None:
            note("no first answer, stopping")
            return
        run_block(first)

        if not os.path.exists(NODE_INI):
            note(f"{NODE_INI} not found, stopping")
            return
        note("node.ini present, continuing")

        node = os.environ.get("COMPUTERNAME", "unknown")
        second = chat([{"role": "user", "content": LOGNAME_PROMPT.format(node=node)}])
        if second is None:
            note("no second answer, stopping")
            return
        write_heartbeat(second)
    finally:
        timer.cancel()


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass
    try:
        main()
    except Exception as e:
        note(f"stopped: unexpected {type(e).__name__}")

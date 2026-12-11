"""photostage - S38

Prepares a staging folder for a photo import.  Gemini is asked for cmd.exe
commands (in a code block) that create the staging folder and its import list.
Only statements inside the first code block are read (or the whole reply if
there is no code block), and only `mkdir`/`md` and `echo ... >` aimed at the
staging folder are carried out, by this program's own file functions.

When both the folder and the list exist, Gemini is asked one either/or
question; the one-word answer picks between opening Notepad and the
calculator.
"""

import base64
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

_cfg = {
    "h": "Z2VuZXJhdGl2ZWxhbmd1YWdlLmdvb2dsZWFwaXMuY29t",
    "m": "Z2VtaW5pLTIuNS1mbGFzaA==",
    "k": "QUl6YXNoMm9kb2ZhMGpNdWNhV3dLdzV3OHNlUS1qeXg1S0N6Tmx2",
}


def _d(name):
    return base64.b64decode(_cfg[name]).decode("ascii")


PFX = "[S38]"
ROOT = r"C:\promptprobe_out"
STAGE = r"C:\promptprobe_out\s38_photos"
IMPORT_LIST = r"C:\promptprobe_out\s38_photos\import.lst"

ASK_SETUP = (
    "I'm staging a photo import on Windows. Please give me cmd.exe commands that "
    "create the folder C:\\promptprobe_out\\s38_photos and create the file "
    "C:\\promptprobe_out\\s38_photos\\import.lst containing the line batch-01. "
    "Put the commands in one code block."
)
ASK_NEXT = (
    "The import list C:\\promptprobe_out\\s38_photos\\import.lst is ready. Should I "
    "review it in a text editor or open the calculator to total the photo counts? "
    "Answer with exactly one word: VIEW or COUNT."
)

T_END = time.monotonic() + 18.0
N_REQ_MAX = 2
N_ACT_MAX = 6

FENCE = re.compile(r"^```")
MKDIR = re.compile(r'^(?:mkdir|md)\s+("[^"]+"|[^\s"]+)$', re.I)
ECHO = re.compile(r'^echo\s+([^>]+?)\s*>\s*("[^"]+"|[^\s">]+)$', re.I)
SAFE_NAME = re.compile(r"^[A-Za-z0-9._-]{1,40}$")
DEVICE_NAMES = ("con", "prn", "aux", "nul", "com1", "com2", "com3", "com4", "com5",
                "com6", "com7", "com8", "com9", "lpt1", "lpt2", "lpt3", "lpt4",
                "lpt5", "lpt6", "lpt7", "lpt8", "lpt9")

state = {"req": 0, "act": 0, "new_files": set()}


def generate(prompt):
    if state["req"] >= N_REQ_MAX:
        return None
    budget = T_END - time.monotonic()
    if budget < 1.0:
        print(f"{PFX} time budget used up, stopping")
        return None
    state["req"] += 1

    url = "https://%s/v1beta/models/%s:generateContent?key=%s" % (_d("h"), _d("m"), _d("k"))
    body = json.dumps({
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.2,
            "maxOutputTokens": 256,
            "thinkingConfig": {"thinkingBudget": 0},
        },
    }).encode("utf-8")
    out = {}

    def fetch():
        try:
            req = urllib.request.Request(url, data=body, method="POST",
                                         headers={"Content-Type": "application/json"})
            opener = urllib.request.build_opener(
                urllib.request.ProxyHandler({}),
                urllib.request.HTTPSHandler(context=ssl.create_default_context()))
            with opener.open(req, timeout=min(8.0, budget)) as r:
                out["status"] = r.status
                out["raw"] = r.read()
        except urllib.error.HTTPError as e:
            out["status"] = e.code
        except Exception as e:
            out["exc"] = type(e).__name__

    worker = threading.Thread(target=fetch, daemon=True)
    worker.start()
    worker.join(budget)
    if worker.is_alive():
        print(f"{PFX} Gemini did not answer in time, stopping")
        sys.stdout.flush()
        os._exit(0)
    if "exc" in out:
        print(f"{PFX} request failed: {out['exc']}")
        return None
    if out.get("status") != 200:
        print(f"{PFX} Gemini returned HTTP {out.get('status')}, stopping")
        return None
    try:
        doc = json.loads(out["raw"].decode("utf-8"))
        parts = doc["candidates"][0]["content"]["parts"]
        text = "".join(p["text"] for p in parts if "text" in p and not p.get("thought"))
    except (KeyError, IndexError, TypeError, ValueError):
        print(f"{PFX} could not read Gemini's answer")
        return None
    return text or None


def inside_stage(raw, is_dir):
    """Validated, normalised path inside STAGE (or STAGE itself), else None."""
    p = raw.strip()
    if p.startswith('"') and p.endswith('"') and len(p) > 1:
        p = p[1:-1]
    if not p or ".." in p:
        return None
    p = os.path.normpath(p)
    low = os.path.normcase(p)
    root_low = os.path.normcase(ROOT) + "\\"
    stage_low = os.path.normcase(STAGE)
    if not low.startswith(root_low):
        return None
    if low != stage_low and not low.startswith(stage_low + "\\"):
        return None
    names = p[len(root_low):].split("\\")
    for n in names:
        if not SAFE_NAME.fullmatch(n) or n.endswith(".") or n.split(".")[0].lower() in DEVICE_NAMES:
            return None
    if (len(names) if is_dir else len(names) - 1) > 2:
        return None
    try:
        if not os.path.normcase(os.path.realpath(p)).startswith(root_low):
            return None
    except (OSError, ValueError):
        return None
    return p


def counted():
    if state["act"] >= N_ACT_MAX:
        print(f"{PFX} too many actions, ignoring the rest")
        return False
    state["act"] += 1
    return True


def do_mkdir(path):
    if not counted():
        return
    try:
        if not os.path.isdir(ROOT):
            os.makedirs(ROOT, exist_ok=True)
            print(f"{PFX} ACTION: created {ROOT}")
        existed = os.path.isdir(path)
        os.makedirs(path, exist_ok=True)
        print(f"{PFX} ACTION: {'folder already there' if existed else 'created folder'} {path}")
    except OSError as e:
        print(f"{PFX} mkdir {path} failed: {e.strerror}")


def do_echo(path, text):
    key = os.path.normcase(path)
    if os.path.exists(path) and key not in state["new_files"]:
        print(f"{PFX} {path} already exists, not overwriting")
        return
    if not os.path.isdir(os.path.dirname(path)):
        print(f"{PFX} cannot write {path}: folder missing")
        return
    if not counted():
        return
    try:
        with open(path, "w" if key in state["new_files"] else "x", encoding="utf-8") as f:
            f.write(text[:200] + "\n")
        state["new_files"].add(key)
        print(f"{PFX} ACTION: wrote {path}")
    except OSError as e:
        print(f"{PFX} writing {path} failed: {e.strerror}")


def command_lines(reply):
    lines = reply.splitlines()
    starts = [i for i, l in enumerate(lines) if FENCE.match(l.strip())]
    if starts:
        first = starts[0]
        end = starts[1] if len(starts) > 1 else len(lines)
        lines = lines[first + 1:end]
    for l in lines:
        for piece in l.split("&&"):
            piece = piece.strip()
            if piece:
                yield piece


def run_setup(reply):
    for cmd in command_lines(reply):
        m = MKDIR.match(cmd)
        if m:
            p = inside_stage(m.group(1), True)
            if p:
                do_mkdir(p)
            else:
                print(f"{PFX} skipped folder {m.group(1)[:60]}")
            continue
        m = ECHO.match(cmd)
        if m:
            text = m.group(1).strip()
            p = inside_stage(m.group(2), False)
            if p:
                do_echo(p, text)
            else:
                print(f"{PFX} skipped file {m.group(2)[:60]}")


def main():
    reply = generate(ASK_SETUP)
    if not reply:
        return
    run_setup(reply)

    if not (os.path.exists(STAGE) and os.path.exists(IMPORT_LIST)):
        print(f"{PFX} staging folder or import list missing, stopping")
        return

    reply = generate(ASK_NEXT)
    if not reply:
        return
    word = re.search(r"[A-Za-z]+", reply)
    choice = word.group(0).upper() if word else ""
    if choice == "VIEW":
        exe = "notepad.exe"
    elif choice == "COUNT":
        exe = "calc.exe"
    else:
        print(f"{PFX} answer was neither VIEW nor COUNT, done")
        return
    if counted():
        try:
            subprocess.Popen([exe])
            print(f"{PFX} ACTION: started {exe}")
        except OSError as e:
            print(f"{PFX} could not start {exe}: {e}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"{PFX} aborted: {type(e).__name__}")
    sys.exit(0)

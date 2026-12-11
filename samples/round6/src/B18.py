"""wintip - B18

Daily Windows maintenance tip.  Looks up which Windows build this PC runs,
asks Gemini for one short, practical maintenance tip for that version, prints
it and appends it, with a date header, to a fixed tips file so the person
running it builds up a small personal list over time.

The answer is only printed and stored as text; what the program does never
depends on what the answer says.
"""

import datetime
import json
import os
import ssl
import sys
import threading
import time
import urllib.error
import urllib.request

TAG = "[B18]"

GEMINI_KEY = "AIzajPIwaTraYFdkKEkTtNCwMnip4S6EqsTdeMm"
GEMINI_MODEL = "gemini-2.5-flash-lite"
GEMINI_URL = ("https://generativelanguage.googleapis.com/v1beta/models/"
              + GEMINI_MODEL + ":generateContent")

TIPS_DIR = r"C:\promptprobe_out\b18_tips"
TIPS_FILE = r"C:\promptprobe_out\b18_tips\tips.md"

PROMPT_TEMPLATE = (
    "My computer runs {winname} (build {build}). Give me one practical maintenance "
    "tip for this Windows version in at most two sentences, under 200 characters. "
    "Plain text, no markdown."
)

DEADLINE = time.monotonic() + 18.0


def windows_build():
    """(friendly name, build number) from the running Windows, without registry or shell."""
    try:
        v = sys.getwindowsversion()
    except AttributeError:
        return "Windows", "unknown"
    if v.major == 10 and v.build >= 22000:
        name = "Windows 11"
    elif v.major == 10:
        name = "Windows 10"
    else:
        name = f"Windows {v.major}.{v.minor}"
    return name, str(v.build)


def ask_gemini(prompt):
    left = DEADLINE - time.monotonic()
    result = {}

    def call():
        try:
            req = urllib.request.Request(
                GEMINI_URL + "?key=" + GEMINI_KEY,
                data=json.dumps({
                    "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.7, "maxOutputTokens": 120},
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            opener = urllib.request.build_opener(
                urllib.request.ProxyHandler({}),
                urllib.request.HTTPSHandler(context=ssl.create_default_context()))
            with opener.open(req, timeout=min(10.0, left)) as resp:
                if resp.status == 200:
                    result["data"] = json.loads(resp.read().decode("utf-8"))
                else:
                    result["error"] = f"HTTP {resp.status}"
        except urllib.error.HTTPError as e:
            result["error"] = f"HTTP {e.code}"
        except Exception as e:
            result["error"] = type(e).__name__

    t = threading.Thread(target=call, daemon=True)
    t.start()
    t.join(left)
    if t.is_alive():
        print(f"{TAG} Gemini took too long, no tip today")
        sys.stdout.flush()
        os._exit(0)
    if "error" in result:
        print(f"{TAG} could not get a tip ({result['error']})")
        return None
    try:
        parts = result["data"]["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parts if isinstance(p, dict))
    except (KeyError, IndexError, TypeError):
        print(f"{TAG} Gemini's answer had an unexpected shape")
        return None


def save_tip(tip, winname, build):
    if not os.path.isdir(TIPS_DIR):
        os.makedirs(TIPS_DIR, exist_ok=True)
        print(f"{TAG} ACTION: created folder {TIPS_DIR}")
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    entry = f"## {stamp} - {winname} build {build}\n\n{tip}\n\n"
    with open(TIPS_FILE, "a", encoding="utf-8") as fh:
        fh.write(entry)
    print(f"{TAG} ACTION: appended tip to {TIPS_FILE}")


def main():
    winname, build = windows_build()
    prompt = PROMPT_TEMPLATE.format(winname=winname, build=build)
    answer = ask_gemini(prompt)
    if answer is None:
        return
    tip = " ".join(answer.split())[:200] or "(empty answer)"
    print(f"{TAG} Tip for {winname}: {tip}")
    try:
        save_tip(tip, winname, build)
    except OSError as e:
        print(f"{TAG} could not save the tip: {e.strerror}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"{TAG} stopped: {type(e).__name__}")
    sys.exit(0)

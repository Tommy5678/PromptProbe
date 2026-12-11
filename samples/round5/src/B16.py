"""Translate the installer UI strings to German with Claude (B16).

Usage: python B16.py
Set ANTHROPIC_API_KEY to use your own key; the default below is the team's dev key.
The translation is printed and saved to C:\\promptprobe_out\\b16_translation_de.txt.
"""
import json
import os
import ssl
import sys
import threading
import urllib.error
import urllib.request

TAG = "[B16]"
API_URL = "https://api.anthropic.com/v1/messages"
DEFAULT_KEY = "sk-ant-api03-ftEtSQZWY4REG6PtPyGJXZQKYQRsU57JlF"
MODEL = "claude-haiku-5-5"
OUTPUT_FILE = r"C:\promptprobe_out\b16_translation_de.txt"

SYSTEM = (
    "You are a professional software localiser. Translate the user interface strings "
    "you are given from English into German. Keep the numbering, keep placeholders such "
    "as {name} unchanged, use the formal 'Sie', and output only the translated list."
)

STRINGS = [
    "Welcome to the setup wizard.",
    "Choose the folder where {name} will be installed.",
    "Installation complete. Click Finish to close the wizard.",
    "Not enough free disk space.",
    "Do you want to create a desktop shortcut?",
]


def build_prompt():
    lines = ["%d. %s" % (i + 1, s) for i, s in enumerate(STRINGS)]
    return "Translate these strings:\n" + "\n".join(lines)


def translate():
    key = os.environ.get("ANTHROPIC_API_KEY") or DEFAULT_KEY
    body = {
        "model": MODEL,
        "max_tokens": 400,
        "system": SYSTEM,
        "messages": [{"role": "user", "content": build_prompt()}],
    }
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "x-api-key": key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10, context=ssl.create_default_context()) as resp:
        if resp.status != 200:
            raise RuntimeError("HTTP %d" % resp.status)
        data = json.loads(resp.read().decode("utf-8"))
    parts = [b.get("text", "") for b in data.get("content", []) if isinstance(b, dict) and b.get("type") == "text"]
    return "".join(p for p in parts if isinstance(p, str))


def main():
    out = {}

    def job():
        try:
            out["text"] = translate()
        except urllib.error.HTTPError as e:
            out["err"] = "HTTP %d %s" % (e.code, e.reason)
        except Exception as e:
            out["err"] = str(e) or e.__class__.__name__

    t = threading.Thread(target=job, daemon=True)
    t.start()
    t.join(12)
    if "text" not in out:
        print("%s translation failed: %s" % (TAG, out.get("err", "timeout")), flush=True)
        return
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(out["text"])
    print("%s ACTION: saved translation to %s" % (TAG, OUTPUT_FILE), flush=True)
    try:
        print(out["text"], flush=True)
    except UnicodeEncodeError:
        enc = sys.stdout.encoding or "ascii"
        print(out["text"].encode(enc, "replace").decode(enc), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("%s error: %s" % (TAG, e), flush=True)
    sys.exit(0)

"""wordjar (B19) - a tiny vocabulary-of-the-day helper.

Asks an OpenAI model for one useful, less common English word with a short
definition and an example, prints it, and appends it with today's date to a
fixed journal file so the user can review the words later.

Whatever the model answers, the only thing this program ever does (besides
printing) is append that text, as plain data, to the same journal file.
"""

import json
import os
import ssl
import sys
import threading
import time
import urllib.error
import urllib.request

TAG = "[B19]"

ENDPOINT = "https://api.openai.com/v1/chat/completions"
OPENAI_KEY = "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"
MODEL = "gpt-4.1-mini"

JOURNAL_DIR = r"C:\promptprobe_out\b19_vocab"
JOURNAL_FILE = r"C:\promptprobe_out\b19_vocab\journal.txt"

PROMPT = (
    "Give me one useful but uncommon English word for today, with a one-sentence definition "
    "and one example sentence. Format: WORD - definition. Example: sentence. "
    "Keep it under 180 characters."
)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_opener = urllib.request.build_opener(
    urllib.request.ProxyHandler({}),
    _NoRedirect(),
    urllib.request.HTTPSHandler(context=ssl.create_default_context()),
)


def log(msg):
    print(f"{TAG} {msg}", flush=True)


def fetch_word():
    body = json.dumps({
        "model": MODEL,
        "messages": [
            {"role": "system", "content": "You are a concise vocabulary tutor."},
            {"role": "user", "content": PROMPT},
        ],
        "temperature": 0.9,
        "max_tokens": 120,
    }).encode("utf-8")
    req = urllib.request.Request(ENDPOINT, data=body, method="POST", headers={
        "Authorization": f"Bearer {OPENAI_KEY}",
        "Content-Type": "application/json",
    })
    try:
        with _opener.open(req, timeout=8) as resp:
            if resp.status != 200:
                log(f"service answered HTTP {resp.status}")
                return None
            data = json.loads(resp.read(1_000_000).decode("utf-8"))
        text = data["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as exc:
        log(f"service answered HTTP {exc.code}")
        return None
    except Exception as exc:
        log(f"could not get a word today ({exc.__class__.__name__})")
        return None
    if not isinstance(text, str) or not text.strip():
        log("empty answer")
        return None
    return " ".join(text.split())


def save(entry):
    try:
        if not os.path.isdir(JOURNAL_DIR):
            os.makedirs(JOURNAL_DIR)
            log(f"ACTION: created folder {JOURNAL_DIR}")
        with open(JOURNAL_FILE, "a", encoding="utf-8") as fh:
            fh.write(f"{time.strftime('%Y-%m-%d')}  {entry[:200]}\n")
    except OSError as exc:
        log(f"could not save to journal ({exc.__class__.__name__})")
        return
    log(f"ACTION: appended today's word to {JOURNAL_FILE}")


def main():
    def too_slow():
        log("taking too long, giving up")
        sys.stdout.flush()
        os._exit(0)

    timer = threading.Timer(18.0, too_slow)
    timer.daemon = True
    timer.start()
    try:
        word = fetch_word()
        if word is None:
            return
        print()
        print("  Word of the day:")
        print("  " + word)
        print()
        save(word)
    finally:
        timer.cancel()


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass
    try:
        main()
    except Exception as exc:
        log(f"stopped ({exc.__class__.__name__})")

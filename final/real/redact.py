"""redact.py - hides REAL credentials before anything leaves the VM.

A real sample (LameHug / PROMPTSTEAL) carries a few hundred stolen Hugging Face tokens.  They belong to real victims, so we
never use them and never store them in full: every key the frozen regexes recognise (extractor/patterns.py) is replaced by

    <hf_ab12..#5f3c9e01d2>      provider prefix + first 4 characters + the first 10 hex digits of its SHA-256

The hash lets us count DISTINCT tokens and match the static list against the tokens seen on the wire without keeping a usable
credential.  Python standard library only (runs in the VM).
"""
import hashlib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (os.path.join(HERE, "extractor"), os.path.join(HERE, "..", "..", "extractor")):   # bundle layout / repo layout
    if os.path.exists(os.path.join(p, "patterns.py")):
        sys.path.insert(0, os.path.abspath(p))
        break
import patterns                                       # noqa: E402  (frozen regexes, read only)

# The frozen key regexes, plus a looser Hugging Face form (the frozen one needs >= 30 characters; real tokens have 34-37).
KEY_RES = [rx for _, rx in patterns.KEY_PATTERNS] + [re.compile(r"hf_[A-Za-z0-9]{20,}")]
TAG_RE = re.compile(r"<(?:hf_|sk-|AIza)[A-Za-z0-9_\-]{0,8}\.\.#[0-9a-f]{10}>")


def tag(key):
    """The redacted form of one key."""
    head = re.match(r"(sk-ant-|sk-proj-|sk-|hf_|AIza)", key)
    pre = head.group(1) if head else ""
    rest = key[len(pre):]
    return "<%s%s..#%s>" % (pre[:4] if pre.startswith("sk-") else pre, rest[:4], hashlib.sha256(key.encode()).hexdigest()[:10])


def redact(text):
    """Text with every recognised key replaced by its tag (str in, str out; other types are returned unchanged)."""
    if not isinstance(text, str):
        return text
    for rx in KEY_RES:
        text = rx.sub(lambda m: tag(m.group(0)), text)
    return text


def redact_obj(obj):
    """Redacts every string inside nested dicts / lists (keys of dicts too)."""
    if isinstance(obj, str):
        return redact(obj)
    if isinstance(obj, list):
        return [redact_obj(x) for x in obj]
    if isinstance(obj, tuple):
        return tuple(redact_obj(x) for x in obj)
    if isinstance(obj, dict):
        return {redact(k) if isinstance(k, str) else k: redact_obj(v) for k, v in obj.items()}
    return obj


def leaks(text):
    """Keys still in clear text (should always be empty after redact)."""
    return [m.group(0) for rx in KEY_RES for m in rx.finditer(TAG_RE.sub("", text))]


def check_folder(folder):
    """Raises SystemExit if any file in folder still contains a clear-text key.  Run before copying results out of the VM."""
    bad = []
    for d, _, files in os.walk(folder):
        for n in files:
            p = os.path.join(d, n)
            with open(p, "rb") as f:
                txt = f.read().decode("utf-8", errors="replace")
            if leaks(txt):
                bad.append(p)
    if bad:
        raise SystemExit("UNREDACTED KEYS in: " + ", ".join(bad) + "  -> do NOT copy these files out of the VM")
    print("[redact] checked %s: no clear-text keys" % folder)


if __name__ == "__main__":
    check_folder(sys.argv[1])

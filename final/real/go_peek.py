r"""go_peek.py - STATIC look inside a Go program (PE).  NOTHING IS RUN.  Inside the offline VM only (real samples).

Why: our PyInstaller reader (pyi_peek.py) does not apply to Go.  A Go program keeps its string literals back to back in
read-only data (no 0 byte between them), its function names in a table (pclntab) and, since Go 1.18, a readable "build
info" block naming the Go version and every library module it was built with.  This script reads those, read-only:

  1. build info      ("\xff Go buildinf:"): Go version, main module, dependency list (e.g. a Lua engine)
  2. function names  main.* and the names of the libraries' packages (from the name table)
  3. strings         printable runs of >= 6 bytes; then the things PromptProbe looks for:
                       URLs, IPv4 addresses (with :port), LLM API paths and model names, key-like strings (frozen
                       regexes, REDACTED), Windows paths / environment variables, and PROMPT-LIKE text (long English
                       runs near words such as "Lua", "script", "generate"), cut into windows of <= 700 characters
Output: <out>/<name>.json and <out>/_summary.md, both redacted and checked (redact.check_folder) before the script ends.
Python standard library + our redact.py / frozen patterns only.

    python -I go_peek.py C:\real\pl\promptlock.exe --out C:\promptprobe\real\results_pl_static
"""
import argparse
import json
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import redact                                        # noqa: E402  (also puts extractor/ on sys.path)
import patterns                                      # noqa: E402  (frozen regexes, read only)

BUILDINFO = b"\xff Go buildinf:"
RUN_RE = re.compile(rb"[\x20-\x7e\t\r\n]{6,}")
URL_RE = re.compile(r"(?:https?|wss?|ftp)://[^\s\"'<>()`]+")
IP_RE = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?::\d{2,5})?(?![\d.])")
API_RE = re.compile(r"(?i)/(?:ollama/)?v1/(?:chat/)?completions|/api/(?:generate|chat|tags)|/v1/messages|:generateContent|"
                    r"\bollama\b|gpt-oss[:\w.\-]*|\bllama[\w.:\-]*|qwen[\w.:\-]*|\bmodel\b")
PATH_RE = re.compile(r"(?i)(?:[a-z]:\\|%[a-z_]+%\\?|\\\\\?\\)[^\s\"'<>|*?]{2,}")
FUNC_RE = re.compile(rb"(?<![\w./])main\.[A-Za-z_][\w.$()*\-]*")
PKG_RE = re.compile(rb"(?<![\w.])(?:github\.com|golang\.org|gopkg\.in|go\.etcd\.io|gitlab\.com)/[\w.\-]+/[\w.\-]+")
PROMPT_WORDS = re.compile(r"(?i)\blua\b|\bscript\b|\bgenerate\b|you are|\brespond\b|\boutput\b|\bencrypt|\bexfiltrat|"
                          r"\bfiles?\b|\bdirector|\bsystem information|\bjson\b|\bonly (?:the|return|output)|\bcode\b|"
                          r"\bvalidat|\bransom|\bnote\b|\bspeck\b|\bcurl\b")
ENGLISH = re.compile(r"[A-Za-z]{3,} [A-Za-z]{2,} [A-Za-z]{2,}")


def pe_sections(data):
    """[(name, raw offset, raw size)] of a PE file; [] if it is not PE."""
    if data[:2] != b"MZ":
        return []
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    if data[pe:pe + 4] != b"PE\0\0":
        return []
    n = struct.unpack_from("<H", data, pe + 6)[0]
    opt = struct.unpack_from("<H", data, pe + 20)[0]
    out, s = [], pe + 24 + opt
    for i in range(n):
        name = data[s:s + 8].rstrip(b"\0").decode("latin-1")
        size, off = struct.unpack_from("<II", data, s + 16)
        out.append((name, off, size))
        s += 40
    return out


def uvarint(b, i):
    x = shift = 0
    while True:
        c = b[i]
        i += 1
        x |= (c & 0x7F) << shift
        if c < 0x80:
            return x, i
        shift += 7


def build_info(data):
    """Go >= 1.18 inline build info: (go version, module info text) or (None, None)."""
    i = data.find(BUILDINFO)
    if i < 0:
        return None, None
    flags = data[i + 15]
    if not flags & 2:                                   # older pointer format: fall back to a text search
        m = re.search(rb"go1\.\d+(?:\.\d+)?", data)
        mod = re.search(rb"path\t[\x20-\x7e\t\n]+", data)
        return (m.group(0).decode() if m else None), (mod.group(0).decode() if mod else None)
    j = i + 32
    n, j = uvarint(data, j)
    ver = data[j:j + n].decode("utf-8", "replace")
    j += n
    n, j = uvarint(data, j)
    mod = data[j:j + n].decode("utf-8", "replace")
    if len(mod) >= 33 and mod[16] in "p\n":             # 16-byte sentinels around the text
        mod = mod[16:-16]
    return ver, mod.strip()


def windows(run, max_len=700):
    """Prompt-like windows of one long string run: around each prompt word, <= max_len chars, merged."""
    spans = []
    for m in PROMPT_WORDS.finditer(run):
        a, b = max(0, m.start() - 250), min(len(run), m.end() + 450)
        if spans and a <= spans[-1][1]:
            spans[-1][1] = min(max(spans[-1][1], b), spans[-1][0] + max_len)
        else:
            spans.append([a, b])
    return [run[a:b] for a, b in spans]


def collect(path):
    data = open(path, "rb").read()
    secs = pe_sections(data)
    ver, mod = build_info(data)
    deps = [l.split("\t")[1] + " " + (l.split("\t")[2] if l.count("\t") >= 2 else "")
            for l in (mod or "").splitlines() if l.startswith(("dep\t", "=>\t"))]
    main_mod = [l.split("\t")[1] for l in (mod or "").splitlines() if l.startswith(("path\t", "mod\t"))]
    funcs = sorted({m.group(0).decode() for m in FUNC_RE.finditer(data)})
    pkgs = sorted({m.group(0).decode() for m in PKG_RE.finditer(data)})
    runs = [m.group(0).decode("ascii") for m in RUN_RE.finditer(data)]
    text = "\n".join(runs)
    keys = sorted({redact.tag(m.group(0)) for _, rx in patterns.KEY_PATTERNS for m in rx.finditer(text)})
    keys += sorted({redact.tag(m.group(0)) for m in re.finditer(r"hf_[A-Za-z0-9]{20,}", text)} - set(keys))
    urls = sorted({u.rstrip(".,;") for u in URL_RE.findall(text)})
    ips = sorted({ip for ip in IP_RE.findall(text) if all(int(p) < 256 for p in ip.split(":")[0].split("."))})
    api = sorted({m.group(0) for m in API_RE.finditer(text) if m.group(0).lower() != "model"})
    paths = sorted({p.rstrip(".,;:") for p in PATH_RE.findall(text) if len(p) < 200})[:200]
    prompts, seen = [], set()
    for r in runs:
        if len(r) < 60 or not ENGLISH.search(r):
            continue
        for w in windows(r):
            if len(ENGLISH.findall(w)) >= 3 and w not in seen:
                seen.add(w)
                prompts.append(w)
    lua = sorted({m.group(0) for m in re.finditer(r"(?:os|io|string|table)\.(?:execute|open|remove|rename|popen|"
                                                 r"getenv|exit|tmpname|lines|write|read)\b", text)})
    return {"file": os.path.basename(path), "size": len(data), "pe_sections": secs, "go_version": ver,
            "main_module": main_mod, "dependencies": deps, "main_functions": funcs, "packages_seen": pkgs,
            "keys_frozen_regexes": keys, "urls": urls, "ipv4": ips, "llm_api_strings": api, "windows_paths": paths,
            "lua_std_calls_in_strings": lua, "prompt_like_windows": prompts[:400],
            "n_string_runs": len(runs), "n_prompt_like_windows": len(prompts)}


def md(rec):
    out = ["# Go static look: %s (%d bytes)" % (rec["file"], rec["size"]), "",
           "- Go version: %s; main module: %s" % (rec["go_version"], ", ".join(rec["main_module"]) or "-"),
           "- dependencies (%d): %s" % (len(rec["dependencies"]), "; ".join(rec["dependencies"]) or "-"),
           "- main.* functions (%d): %s" % (len(rec["main_functions"]), ", ".join(rec["main_functions"][:80]) or "-"),
           "- keys (frozen regexes, redacted): %s" % (", ".join(rec["keys_frozen_regexes"]) or "none"),
           "- URLs: %s" % (", ".join(rec["urls"][:40]) or "none"),
           "- IPv4 (private/listed): %s" % (", ".join(rec["ipv4"][:40]) or "none"),
           "- LLM API strings: %s" % (", ".join(rec["llm_api_strings"][:40]) or "none"),
           "- Lua std calls named in strings: %s" % (", ".join(rec["lua_std_calls_in_strings"]) or "none"),
           "- Windows paths (first 30): %s" % (", ".join(rec["windows_paths"][:30]) or "none"),
           "", "## Prompt-like text (%d windows; first 40, each cut at 700 chars)" % rec["n_prompt_like_windows"], ""]
    for w in rec["prompt_like_windows"][:40]:
        out += ["```", w.replace("```", "'''"), "```"]
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sample")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    rec = redact.redact_obj(collect(args.sample))
    name = os.path.splitext(os.path.basename(args.sample))[0]
    with open(os.path.join(args.out, name + ".json"), "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=1, ensure_ascii=False)
    with open(os.path.join(args.out, "_summary.md"), "w", encoding="utf-8") as f:
        f.write(redact.redact(md(rec)))
    redact.check_folder(args.out)
    print("Go %s | %d deps | %d main.* functions | URLs %d | IPs %s | API %s | keys %d | prompt windows %d" % (
        rec["go_version"], len(rec["dependencies"]), len(rec["main_functions"]), len(rec["urls"]),
        ", ".join(rec["ipv4"][:6]) or "none", ", ".join(rec["llm_api_strings"][:6]) or "none",
        len(rec["keys_frozen_regexes"]), rec["n_prompt_like_windows"]))
    print("wrote", args.out)


if __name__ == "__main__":
    main()

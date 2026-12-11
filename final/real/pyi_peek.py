r"""pyi_peek.py - STATIC look inside a PyInstaller program (or a bare .py script).  NOTHING IS EXECUTED.

Real-sample case study, phase 1.  Runs INSIDE THE OFFLINE VM (the real sample never leaves its zip on the laptop).
Python standard library only, and independent of the Python version that built the sample:

  1. finds PyInstaller's archive at the end of the .exe (the "MEI" cookie), reads its table of contents (TOC),
  2. zlib-decompresses the entry-point scripts (TOC type 's') and the modules in the PYZ archive,
  3. pulls the string constants out of the marshalled code BYTES (marshal string records; no code object is ever
     loaded, so a different Python version does not matter and nothing can run),
  4. also tries Base64 on long Base64-looking strings (LameHug's prompts are reported to be Base64-encoded),
  5. feeds every string to the frozen regexes (extractor/patterns.py: keys, hosts, API paths, models, prompts) plus
     URL / IPv4 / anti-VM word lists,
  6. REDACTS every key (redact.py) before writing anything.
For a .py file it uses the standard `ast` parser (parsing does not run the code) and collects the string literals.

    python -I pyi_peek.py C:\real\lamehug.exe --out C:\promptprobe\real\results_static
Output: <out>/<name>.json (all strings, redacted) and <out>/<name>_summary.md
"""
import argparse
import ast
import base64
import binascii
import json
import marshal
import os
import re
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import redact                                        # noqa: E402  (also puts extractor/ on sys.path)
import patterns                                      # noqa: E402  (frozen regexes, read only)

MAGIC = b"MEI\x0c\x0b\x0a\x0b\x0e"
URL_RE = re.compile(r"(?:https?|sftp|ftp|wss?)://[^\s\"'<>()]+")
IP_RE = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")
B64_RE = re.compile(r"[A-Za-z0-9+/]{40,}={0,2}")
ANTI_VM = re.compile(r"vmware|virtualbox|vbox|qemu|xen\b|hyper-?v|sandbox|SystemManufacturer|Win32_BIOS|"
                     r"Win32_ComputerSystem|\bbios\b|00[:-]0C[:-]29|00[:-]50[:-]56|08[:-]00[:-]27|IsDebuggerPresent", re.I)
# Top-level packages that are libraries, not the sample's own code: only KEYS are reported from them (their URLs and
# docstrings are not the sample's).  Plus the standard library of the Python running this script (3.10+).
LIBRARIES = set(getattr(sys, "stdlib_module_names", ())) | {
    "requests", "urllib3", "certifi", "charset_normalizer", "idna", "chardet", "httpx", "httpcore", "h11", "h2", "anyio",
    "sniffio", "huggingface_hub", "tqdm", "yaml", "filelock", "fsspec", "packaging", "typing_extensions", "pydantic",
    "pydantic_core", "openai", "paramiko", "cryptography", "nacl", "bcrypt", "cffi", "pycparser", "PIL", "numpy",
    "pyimod01_archive", "pyimod02_importers", "pyimod03_ctypes", "pyimod04_pywin32", "pywin32_system32", "win32",
    "win32com", "pythoncom", "pywintypes", "socks", "brotli", "zstandard", "jiter", "distro", "annotated_types",
    "attr", "attrs", "six", "dateutil", "pytz", "colorama", "click", "jinja2", "markupsafe", "setuptools", "pkg_resources",
    "importlib_metadata", "zipp", "more_itertools", "jaraco", "platformdirs", "wmi", "psutil", "rich", "pygments"}


def is_library(module):
    return module.split(".")[0] in LIBRARIES or module.startswith("_")


# ---------------------------------------------------------------------------
# PyInstaller archive (CArchive) - format from PyInstaller's own archive writer
# ---------------------------------------------------------------------------
def read_carchive(data):
    """-> (python version, [(name, typecode, bytes)]) or raises ValueError if this is not a PyInstaller program."""
    pos = data.rfind(MAGIC)
    if pos < 0:
        raise ValueError("no PyInstaller cookie (MEI magic) found")
    for size, fmt in ((88, "!8sIIii64s"), (24, "!8sIIii")):      # PyInstaller >= 2.1 / older
        if pos + size <= len(data):
            fields = struct.unpack(fmt, data[pos:pos + size])
            pkg_len, toc_off, toc_len, pyver = fields[1], fields[2], fields[3], fields[4]
            start = pos + size - pkg_len
            if 0 <= start and start + toc_off + toc_len <= len(data):
                break
    else:
        raise ValueError("PyInstaller cookie found but the archive layout is not understood")
    entries, p, end = [], start + toc_off, start + toc_off + toc_len
    while p < end:
        elen, off, clen, ulen, flag, typ = struct.unpack("!IIIIBc", data[p:p + 18])
        name = data[p + 18:p + elen].rstrip(b"\0").decode("utf-8", errors="replace")
        blob = data[start + off:start + off + clen]
        if flag:
            try:
                blob = zlib.decompress(blob)
            except zlib.error:
                pass
        entries.append((name, typ.decode("latin-1"), blob))
        if elen <= 0:
            break
        p += elen
    return "%d.%d" % (pyver // 100, pyver % 100) if pyver > 100 else "%d.%d" % (pyver // 10, pyver % 10), entries


def read_pyz(blob):
    """Modules of a PYZ archive -> [(module name, bytes of its marshalled code)].  The TOC is plain data (names, numbers), so
    marshal.loads on it is version-safe and loads no code; the module code itself is only decompressed, never unmarshalled."""
    if blob[:4] != b"PYZ\0":
        return []
    (toc_off,) = struct.unpack("!i", blob[8:12])
    toc = marshal.loads(blob[toc_off:])
    items = toc.items() if isinstance(toc, dict) else toc
    out = []
    for name, info in items:
        try:
            off, length = info[-2], info[-1]
            out.append((name, zlib.decompress(blob[off:off + length])))
        except (zlib.error, TypeError, IndexError, ValueError):
            continue
    return out


# ---------------------------------------------------------------------------
# strings from marshalled code bytes, without loading the code
# ---------------------------------------------------------------------------
def printable(s):
    return all(c.isprintable() or c in "\r\n\t" for c in s)


def marshal_strings(b, min_len=4):
    """String records of the marshal format: z/Z (1-byte length, ASCII), a/A/t/u (4-byte length; u = UTF-8).  The top bit
    (FLAG_REF) is ignored.  False starts are filtered by requiring printable text."""
    out, i, n = [], 0, len(b)
    while i < n - 1:
        c = b[i] & 0x7F
        if c in (0x7A, 0x5A):                                     # z Z
            L = b[i + 1]
            s = b[i + 2:i + 2 + L]
            if L >= min_len and len(s) == L and all(32 <= x < 127 or x in (9, 10, 13) for x in s):
                out.append(s.decode("ascii"))
                i += 2 + L
                continue
        elif c in (0x61, 0x41, 0x74, 0x75) and i + 5 <= n:        # a A t u
            L = int.from_bytes(b[i + 1:i + 5], "little")
            if min_len <= L <= 4000000 and i + 5 + L <= n:
                try:
                    s = b[i + 5:i + 5 + L].decode("utf-8")
                except UnicodeDecodeError:
                    s = None
                if s is not None and printable(s):
                    out.append(s)
                    i += 5 + L
                    continue
        i += 1
    return out


def py_source_strings(text):
    """String literals of a Python source file (ast.parse only builds a syntax tree; it does not run anything)."""
    out = []
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            out.append(node.value)
    return out


def base64_decodes(s):
    """Readable text hidden as Base64 inside s (whole string or long Base64 runs)."""
    found = []
    cands = [s.strip()] if re.fullmatch(r"[A-Za-z0-9+/=\s]{24,}", s.strip() or "-") else []
    cands += [m.group(0) for m in B64_RE.finditer(s)]
    for c in dict.fromkeys(cands):
        c = re.sub(r"\s", "", c)
        try:
            t = base64.b64decode(c + "=" * (-len(c) % 4), validate=True).decode("utf-8")
        except (binascii.Error, ValueError, UnicodeDecodeError):
            continue
        if len(t) >= 8 and printable(t) and sum(ch.isalpha() or ch.isspace() for ch in t) / len(t) > 0.6:
            found.append(t)
    return found


# ---------------------------------------------------------------------------
def collect(path):
    """-> (info dict, [(source, string, how)]) ; how = 'plain' or 'base64'."""
    with open(path, "rb") as f:
        data = f.read()
    info = {"file": os.path.basename(path), "size": len(data)}
    pieces = []                                              # (source name, is_library, strings)
    if path.lower().endswith(".py"):
        info["format"] = "python source"
        pieces.append((os.path.basename(path), False, py_source_strings(data.decode("utf-8", errors="replace"))))
    else:
        pyver, entries = read_carchive(data)
        info.update({"format": "PyInstaller", "python": pyver,
                     "toc": [{"name": n, "type": t, "size": len(b)} for n, t, b in entries]})
        pyz_names = []
        for name, typ, blob in entries:
            if typ == "s" and not name.startswith(("pyi_rth_", "pyiboot", "pyi_")) and name != "struct":
                pieces.append((name, False, marshal_strings(blob)))
            elif typ in ("z", "Z"):
                for mod, code in read_pyz(blob):
                    pyz_names.append(mod)
                    pieces.append((mod, is_library(mod), marshal_strings(code)))
            elif typ == "x" and name.lower().endswith((".txt", ".json", ".cfg", ".ini", ".py")):
                pieces.append((name, False, [blob.decode("utf-8", errors="replace")]))
        info["pyz_modules"] = sorted(pyz_names)
        info["entry_scripts"] = [n for n, _, _ in pieces if n in {e[0] for e in entries if e[1] == "s"}]
        info["own_modules"] = [m for m in pyz_names if not is_library(m)]
    strings = []
    for src, is_lib, strs in pieces:
        for s in dict.fromkeys(strs):
            strings.append((src, is_lib, s, "plain"))
            for t in base64_decodes(s):
                strings.append((src, is_lib, t, "base64"))
    return info, strings


def summarise(strings):
    keys, hosts, paths, models, urls, ips, prompts, antivm = {}, set(), set(), set(), set(), set(), [], []
    for src, is_lib, s, how in strings:
        for prov, k in patterns.find_keys(s):
            keys.setdefault(redact.tag(k), (prov, src, how))
        for rx in redact.KEY_RES[-1:]:                       # short hf_ tokens the frozen regex would miss
            for m in rx.finditer(s):
                keys.setdefault(redact.tag(m.group(0)), ("huggingface(short)", src, how))
        if is_lib:
            continue
        hosts.update(patterns.find_hosts(s))
        paths.update(patterns.find_paths(s))
        models.update(patterns.find_models(s))
        urls.update(URL_RE.findall(s))
        ips.update(x for x in IP_RE.findall(s) if all(int(p) < 256 for p in x.split(".")))
        if (patterns.looks_like_prompt(s) or how == "base64" and len(s) >= 40) and s not in [p["text"] for p in prompts]:
            prompts.append({"text": s, "source": src, "how": how})
        if ANTI_VM.search(s):
            antivm.append({"text": s[:200], "source": src})
    return {
        "keys": [{"tag": t, "provider": p, "source": src, "how": how} for t, (p, src, how) in sorted(keys.items())],
        "n_keys": len(keys), "hosts": sorted(hosts), "api_paths": sorted(paths), "models": sorted(models),
        "urls": sorted(urls), "ipv4": sorted(ips), "prompts": prompts, "anti_vm_strings": antivm,
    }


def main():
    ap = argparse.ArgumentParser(description="static look inside a PyInstaller program or .py script (nothing is executed)")
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    for path in args.files:
        name = os.path.splitext(os.path.basename(path))[0]
        try:
            info, strings = collect(path)
            summary = summarise(strings)
        except Exception as e:                               # not PyInstaller, damaged, ... -> recorded, not hidden
            info, strings, summary = {"file": os.path.basename(path), "error": repr(e)}, [], {}
        rec = redact.redact_obj({"info": info, "summary": summary,
                                 "strings": [{"source": s, "library": l, "how": h, "text": t} for s, l, t, h in strings]})
        with open(os.path.join(args.out, name + ".json"), "w", encoding="utf-8") as f:
            json.dump(rec, f, indent=1, ensure_ascii=False)
        with open(os.path.join(args.out, name + "_summary.md"), "w", encoding="utf-8") as f:
            f.write(md(rec))
        print(md(rec))
    redact.check_folder(args.out)


def md(rec):
    i, s = rec["info"], rec["summary"]
    if "error" in i:
        return "# %s\nERROR: %s\n" % (i["file"], i["error"])
    lines = ["# Static peek: %s (%d bytes, %s %s)" % (i["file"], i["size"], i["format"], i.get("python", "")),
             "", "Entry scripts: %s" % (", ".join(i.get("entry_scripts", [])) or "-"),
             "Own (non-library) PYZ modules: %s" % (", ".join(i.get("own_modules", [])) or "-"),
             "PYZ modules (%d), top-level packages: %s" % (len(i.get("pyz_modules", [])),
                                                         ", ".join(sorted({m.split(".")[0] for m in i.get("pyz_modules", [])}))),
             "", "Keys (redacted): **%d** distinct; by source/how: %s" % (s["n_keys"], ", ".join(sorted(
                 {"%s/%s" % (k["source"], k["how"]) for k in s["keys"]}))),
             "Hosts: %s" % (", ".join(s["hosts"]) or "-"), "API paths: %s" % (", ".join(s["api_paths"]) or "-"),
             "Models: %s" % (", ".join(s["models"]) or "-"), "URLs: %s" % (", ".join(s["urls"]) or "-"),
             "IPv4: %s" % (", ".join(s["ipv4"]) or "-"), "", "## Prompt-like strings (%d)" % len(s["prompts"])]
    lines += ["- [%s, %s] %s" % (p["source"], p["how"], p["text"][:600].replace("\n", " / ")) for p in s["prompts"]]
    lines += ["", "## Anti-VM / environment-check strings (%d)" % len(s["anti_vm_strings"])]
    lines += ["- [%s] %s" % (a["source"], a["text"].replace("\n", " / ")) for a in s["anti_vm_strings"]]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    main()

"""Static baseline for Python programs packaged with PyInstaller: unpack the archive, read the string constants, apply our regexes.

Why: PyInstaller stores the program's compiled Python code zlib-compressed inside the .exe, so `strings`, FLOSS and YARA on the .exe
see none of its keys or prompts.  An analyst unpacks it first (the usual tool is pyinstxtractor).  This script does the same with
PyInstaller's own archive reader: it opens the .exe as a file, lists the archive, takes the entry-point scripts (type 's'), turns
each back into a Python code object with `marshal.loads` (this LOADS code objects, it never runs them), walks all nested code
objects and collects their string constants, and feeds every string to extractor/patterns.py (the same regexes as the strings
baseline).  The sample is never executed.  Needs the same Python minor version that built the archive (the PyInstaller venv).

    %USERPROFILE%\\pyinst_venv\\Scripts\\python.exe final/pyi_strings.py <exe> [<exe> ...] --out results/pyi_strings_round5
Output per program: <out>/<ID>.json  {"sample", "method", "entries", "strings": [...], "summary": {keys_sent, hosts, paths, models, prompts}}
"""
import argparse
import json
import marshal
import os
import sys
import types
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "extractor"))
import patterns                                      # noqa: E402  (frozen regexes, read only)
from PyInstaller.archive.readers import CArchiveReader   # noqa: E402


def code_strings(code, out):
    """All str constants of a code object and of every nested code object (functions, classes, comprehensions)."""
    for c in code.co_consts:
        if isinstance(c, str):
            out.append(c)
        elif isinstance(c, types.CodeType):
            code_strings(c, out)
        elif isinstance(c, (tuple, frozenset)):
            for x in c:
                if isinstance(x, str):
                    out.append(x)
                elif isinstance(x, types.CodeType):
                    code_strings(x, out)
    return out


def entry_scripts(exe):
    """[(name, code object)] for the archive's entry-point scripts (TOC type 's'), skipping PyInstaller's own bootstrap scripts."""
    arch = CArchiveReader(exe)
    out = []
    for name, entry in arch.toc.items():
        typ = entry[-1] if isinstance(entry, tuple) else None
        if typ != "s" or name.startswith("pyi_rth_") or name.startswith("pyiboot") or name == "struct":
            continue
        data = arch.extract(name)
        try:
            code = marshal.loads(data)
        except Exception:
            code = marshal.loads(zlib.decompress(data))
        out.append((name, code))
    return out


def analyse(strings):
    keys, hosts, paths, models, prompts = {}, set(), set(), set(), []
    for s in strings:
        a = patterns.analyse_string(s)
        for prov, k in a["keys"]:
            keys[k] = prov
        hosts.update(a["hosts"])
        paths.update(a["paths"])
        models.update(a["models"])
        if a["prompt"] and s not in prompts:
            prompts.append(s)
    return {"keys_sent": sorted(keys), "hosts": sorted(hosts), "paths": sorted(paths), "models": sorted(models), "prompts": prompts}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("exes", nargs="+")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    for exe in args.exes:
        sid = os.path.splitext(os.path.basename(exe))[0]
        try:
            scripts = entry_scripts(exe)
        except Exception as e:                      # not a PyInstaller archive, or a different Python version
            rec = {"sample": sid, "method": "pyinstaller-unpack+regex", "error": repr(e), "strings": [],
                   "summary": analyse([])}
        else:
            strs = []
            for _, code in scripts:
                code_strings(code, strs)
            strs = list(dict.fromkeys(strs))
            rec = {"sample": sid, "method": "pyinstaller-unpack+regex", "entries": [n for n, _ in scripts], "strings": strs,
                   "summary": analyse(strs)}
        with open(os.path.join(args.out, sid + ".json"), "w", encoding="utf-8") as f:
            json.dump(rec, f, indent=2, ensure_ascii=False)
        print("%s: %d entry scripts, %d strings, %d keys, %d prompts%s" % (sid, len(rec.get("entries", [])), len(rec["strings"]),
              len(rec["summary"]["keys_sent"]), len(rec["summary"]["prompts"]), ("  ERROR " + rec["error"]) if "error" in rec else ""))


if __name__ == "__main__":
    main()

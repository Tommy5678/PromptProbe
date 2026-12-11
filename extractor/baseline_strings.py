"""
baseline_strings.py - the "current practice" baseline: run `strings` on the
binary (ASCII + UTF-16LE) and apply the regexes from patterns.py.
No disassembly, no data flow, no decoding - like a YARA rule or the regex
key-hunting described by SentinelLabs.

Because it cannot see HOW a string is used, every key it finds is reported as
"sent" (it cannot recognise decoys), and it cannot see strings that only
exist after runtime decoding (S3).

Runs on the laptop; only READS the .exe files, never runs them.

Output: results/baseline/<sample>.json with the same "summary" layout as the
IDA extractor, so eval/score.py can compare both.

Usage:  python extractor/baseline_strings.py [samples/bin/*.exe]
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import patterns  # noqa: E402

MIN_LEN = 4
ASCII_RE = re.compile(rb"[\x20-\x7e]{%d,}" % MIN_LEN)
UTF16_RE = re.compile(rb"(?:[\x20-\x7e]\x00){%d,}" % MIN_LEN)


def extract_strings(data):
    """[(offset, encoding, text)] like `strings -a` + `strings -a -el`."""
    out = [(m.start(), "ascii", m.group(0).decode("ascii")) for m in ASCII_RE.finditer(data)]
    out += [(m.start(), "utf16", m.group(0).decode("utf-16le")) for m in UTF16_RE.finditer(data)]
    return out


def analyse(path):
    with open(path, "rb") as f:
        data = f.read()
    strings = extract_strings(data)
    candidates = []
    keys, hosts, paths, models, prompts = {}, set(), set(), set(), []
    for off, enc, s in strings:
        a = patterns.analyse_string(s)
        if not (a["keys"] or a["hosts"] or a["paths"] or a["models"] or a["prompt"]):
            continue
        candidates.append({"offset": hex(off), "encoding": enc, "text": s,
                           "keys": a["keys"], "hosts": a["hosts"], "paths": a["paths"],
                           "models": a["models"], "prompt": a["prompt"]})
        for prov, k in a["keys"]:
            keys[k] = prov
        hosts.update(a["hosts"])
        paths.update(a["paths"])
        models.update(a["models"])
        if a["prompt"] and s not in prompts:
            prompts.append(s)
    return {
        "sample": os.path.splitext(os.path.basename(path))[0],
        "method": "baseline_strings",
        "n_strings": len(strings),
        "candidates": candidates,
        "summary": {
            "keys_sent": sorted(keys),         # baseline cannot tell sent keys from decoys
            "decoys": [],
            "hosts": sorted(hosts),
            "paths": sorted(paths),
            "models": sorted(models),
            "prompts": prompts,
        },
    }


def main():
    files = sys.argv[1:] or sorted(glob.glob(os.path.join(ROOT, "samples", "bin", "*.exe")))
    out_dir = os.path.join(ROOT, "results", "baseline")
    os.makedirs(out_dir, exist_ok=True)
    for p in files:
        r = analyse(p)
        with open(os.path.join(out_dir, r["sample"] + ".json"), "w", encoding="utf-8") as f:
            json.dump(r, f, indent=2)
        s = r["summary"]
        print("%-4s strings=%-5d keys=%d hosts=%d paths=%d models=%d prompts=%d"
              % (r["sample"], r["n_strings"], len(s["keys_sent"]), len(s["hosts"]),
                 len(s["paths"]), len(s["models"]), len(s["prompts"])))
    print("written to", os.path.relpath(out_dir, ROOT))


if __name__ == "__main__":
    main()

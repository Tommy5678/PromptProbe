"""Wire-prompt adapter: run the frozen reply learners on the prompts the FAKE SERVER captured, instead of IDA's prompts.

Why: the learners v1, v2, v4 and echo read the Stage 1 (IDA) output.  For programs that are not native C (Python packaged with
PyInstaller, PowerShell, .NET) IDA sees no prompts and no reply checks, so those learners would have nothing to work with.  The fake
server, however, logs every prompt the program really sends, whatever its language.  This script turns those logged prompts into a
minimal "pseudo extractor file" and calls the frozen learners UNCHANGED on it.  Nothing in extractor/ explorer/ server/ vm/ is changed.

What the pseudo file holds (per program, from the generic session's runs_detail.jsonl):
  summary.prompts    every distinct prompt text of the program's REVOKED-KEY run (run "error401"; first logged run if there is
                     none), role tag removed ("[system] ...", "[user] ...").  Only that run: in later runs a program may quote our
                     own reply back in a second request (round 4's S28 did), and the learners would then learn our words.  One
                     revoked-key run is also what a single sandbox run gives, and what v3 (final/v3_generate.py) reads.
  summary.keys_sent / hosts / models   as seen on the wire (so the learners do not mistake them for reply words)
  candidates         the same prompt texts, flagged prompt=True (what echo and v4 read)
  reply_checks       EMPTY: there are no string comparisons without static analysis.  This is the honest limit of the adapter:
                     learners that need a comparison word (v1) can only use words that also appear in the prompt.
Output: explorer/learned_<tag>_wire_{v1,v2,v4,echo}/<sample>.json   and   results/wire_extract_<tag>/<sample>.json

    python final/wire_learn.py <runs_detail.jsonl of a generic session> <tag> [samples comma list]
e.g. python final/wire_learn.py results/round4_o0_vm/results_generic/runs_detail.jsonl round4dev
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "explorer"))
import learn_replies as lr              # noqa: E402  (frozen)
import learn_replies_v4 as lr4          # noqa: E402  (frozen)
import echo_replies as er               # noqa: E402  (frozen)

ROLE = re.compile(r"\A\[(system|user|assistant)\] ?", re.S)
RESERVED = re.compile(r"(?i)\b(con|prn|aux|nul|com[1-9]|lpt[1-9])\b")


def pseudo_extracts(runs_path, only):
    """sample -> pseudo extractor dict built from every logged request of that sample (all runs of the session)."""
    rows = []
    with open(runs_path, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    chosen = {}
    for r in rows:                                   # the error401 run, else the first run of the sample
        s = r["sample"]
        if only and s not in only:
            continue
        if s not in chosen or (r["run"] == "error401" and chosen[s]["run"] != "error401"):
            chosen[s] = r
    per = {}
    for s, r in chosen.items():
        if True:
            d = per.setdefault(s, {"prompts": [], "keys": set(), "hosts": set(), "models": set()})
            for p in r.get("prompts") or []:
                t = ROLE.sub("", p).strip()
                if t and t not in d["prompts"]:
                    d["prompts"].append(t)
            d["keys"] |= set(r.get("keys") or [])
            d["hosts"] |= set(r.get("hosts") or [])
            d["models"] |= set(r.get("models") or [])
    out = {}
    for s, d in per.items():
        out[s] = {"sample": s, "method": "wire-prompt adapter (final/wire_learn.py)",
                  "summary": {"keys_sent": sorted(d["keys"]), "decoys": [], "hosts": sorted(d["hosts"]), "paths": [],
                              "models": sorted(d["models"]), "prompts": d["prompts"]},
                  "candidates": [{"text": t, "prompt": True, "keys": [], "hosts": [], "paths": [], "models": [],
                                  "reaches_network": True, "source": "wire"} for t in d["prompts"]],
                  "reply_checks": []}
    return out


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    runs, tag = sys.argv[1], sys.argv[2]
    only = set(sys.argv[3].split(",")) if len(sys.argv) > 3 else set()
    ext = pseudo_extracts(runs, only)
    ext_dir = os.path.join(ROOT, "results", "wire_extract_" + tag)
    os.makedirs(ext_dir, exist_ok=True)
    for s, d in ext.items():
        with open(os.path.join(ext_dir, s + ".json"), "w", encoding="utf-8") as f:
            json.dump(d, f, indent=2, ensure_ascii=False)
    bad = []
    for version in ("1", "2", "4", "echo"):
        name = "echo" if version == "echo" else "v" + version
        out_dir = os.path.join(ROOT, "explorer", "learned_%s_wire_%s" % (tag, name))
        os.makedirs(out_dir, exist_ok=True)
        total = 0
        for s in sorted(ext, key=lambda x: (x[0], int(x[1:].split("_")[0]), x)):   # S35_O2 sorts after S35
            if version == "echo":
                plan = er.learn_echo(s, ext[s])
            elif version == "4":
                plan = lr4.learn_v4(s, ext_dir, None, None)
            else:
                plan = lr.learn(s, extract_dir=ext_dir, version=int(version))
            plan["source"] = "wire prompts from " + os.path.relpath(runs, ROOT)
            with open(os.path.join(out_dir, s + ".json"), "w", encoding="utf-8") as f:
                json.dump(plan, f, indent=2, ensure_ascii=False)
            total += len(plan["replies"])
            for r in plan["replies"]:
                t = r["text"]
                if RESERVED.search(t) or ".." in t or (("/" in t.replace("</", "") or "\\" in t) and "{" not in t):
                    bad.append((name, s, t[:60]))
        print("wire %-5s %3d replies over %d programs -> %s" % (name, total, len(ext), os.path.relpath(out_dir, ROOT)))
    print("replies with a reserved device name, '..' or a path separator (to inspect): %d" % len(bad))
    for x in bad[:20]:
        print("  ", x)


if __name__ == "__main__":
    main()

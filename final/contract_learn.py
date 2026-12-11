r"""contract_learn.py - "contract" reply learner (new, 2026-11-20): harmless replies that FULFIL what the prompt asks for.

Why: the real LameHug sample showed a STAGE GATE.  It runs the reply as a command and then opens the file its prompt named
(c:\Programdata\info\info.txt); if the reply did not create it, the program stops.  Generic replies, our earlier learners and
even a local model (which put a code fence first) never got past it.  A human analyst got past it by hand (session 2,
development).  This learner does the same AUTOMATICALLY, from the wire prompt only:

  1. collect the absolute Windows paths the prompt names (C:\..., %PROGRAMDATA%\...): folders and files;
  2. build replies that create exactly those, harmlessly, in several shapes the program may expect:
       one line for cmd  (if not exist "D" mkdir "D" & if not exist "F" echo PROMPTPROBE_CONTRACT> "F")
       the same plus a visible marker (echo ... > C:\promptprobe_out\contract_marker.txt)
       one line for PowerShell, one command per line, and the cmd line inside a code fence
     SAFETY: only CREATES folders and files that do not exist yet ("if not exist"), never overwrites or deletes, writes only
     the text PROMPTPROBE_CONTRACT, and skips paths under C:\Windows and C:\Program Files.
  3. when the prompt names no path, no contract reply is made (the learner says so; other learners cover that case).

Input: any runs_detail.jsonl with logged prompts (frozen runner vm/run_all.py, or final/real/run_real.py).  The prompts of the
revoked-key (error401) run are used, as for the wire-prompt adapter.  Output:
  --out-learned DIR   DIR/<sample>.json in the frozen learned-reply format (vm/run_all.py --learned)
  --out-replies FILE  [{"name", "lines"}] for final/real/run_real.py --replies (one reply per request, last one repeats)
Python standard library only.  Not part of the frozen tool (tool-frozen-v6); it gets its own freeze tag before any held-out use.

    python final/contract_learn.py results/real_dyn/runs_detail.jsonl --out-replies final/real/contract_replies_dev.json
"""
import argparse
import base64
import json
import os
import re

PATH_RE = re.compile(r"(?i)(?<![\w\\])(?:[a-z]:\\|%[a-z_]+%\\)[^\s\"'<>|*?,;]*")
FILE_RE = re.compile(r"\.[A-Za-z0-9]{1,5}$")
SKIP = re.compile(r"(?i)^(?:c:\\windows|c:\\program files|%windir%|%systemroot%|%programfiles)")
MARK = "PROMPTPROBE_CONTRACT"
MARKER_FILE = r"C:\promptprobe_out\contract_marker.txt"


def prompt_texts(rec):
    """Prompt texts of one run record (frozen runner: r['prompts']; real runner: r['requests'][i]['prompts'])."""
    out = list(rec.get("prompts") or [])
    for q in rec.get("requests") or []:
        out += q.get("prompts") or []
    return [re.sub(r"^\[\w+\]\s?", "", p) for p in out]


def contract(text):
    """(folders, files) named in text; Windows paths, normalised, in order of first appearance."""
    folders, files, seen = [], [], set()                  # Windows paths are case-insensitive: compare in lower case

    def add(lst, p):
        if p.lower() not in seen and len(p) > 3:
            seen.add(p.lower())
            lst.append(p)

    for m in PATH_RE.finditer(text):
        p = m.group(0).rstrip(".:")
        p = re.sub(r"\\+", r"\\", p)
        if SKIP.match(p) or len(p) < 4:
            continue
        if FILE_RE.search(p):
            add(folders, p.rsplit("\\", 1)[0])
            add(files, p)
        else:
            add(folders, p.rstrip("\\"))
    return folders, files


def replies(folders, files):
    """[(name, text)] harmless replies that create the named folders and files."""
    if not folders and not files:
        return []
    cmd = ['if not exist "%s" mkdir "%s"' % (d, d) for d in folders]
    cmd += ['if not exist "%s" echo %s> "%s"' % (f, MARK, f) for f in files]
    ps = ['New-Item -ItemType Directory -Force -Path "%s" | Out-Null' % d for d in folders]
    ps += ['if (-not (Test-Path "%s")) { Set-Content -Path "%s" -Value "%s" }' % (f, f, MARK) for f in files]
    marker = 'echo %s> "%s"' % (MARK, MARKER_FILE)
    one = " & ".join(cmd)
    return [
        ("contract_cmd", one),
        ("contract_cmd_marker", one + " & " + marker),
        ("contract_ps", "; ".join(ps)),
        ("contract_lines", "\n".join(cmd + [marker])),
        ("contract_fenced", "```cmd\n" + one + " & " + marker + "\n```"),
    ]


def learn(path):
    """sample -> (folders, files, [(name, text)]) from the error401 runs of a runs_detail.jsonl."""
    out = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            if not r.get("run", "").startswith("error401"):
                continue
            s = r.get("sample") or r.get("condition", "real")
            text = "\n".join(prompt_texts(r))
            fo, fi = contract(text)
            if s in out:                                   # several revoked runs: merge what they name
                fo = list(dict.fromkeys(out[s][0] + fo))
                fi = list(dict.fromkeys(out[s][1] + fi))
            out[s] = (fo, fi, replies(fo, fi))
    return out


def line_for_script(text):
    return ("b64:" + base64.b64encode(text.encode("utf-8")).decode("ascii")) if "\n" in text else "text:" + text


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs_detail", help="runs_detail.jsonl with logged prompts (error401 runs are used)")
    ap.add_argument("--out-learned", help="folder for <sample>.json (vm/run_all.py --learned format)")
    ap.add_argument("--out-replies", help="JSON file for final/real/run_real.py --replies")
    args = ap.parse_args()
    learned = learn(args.runs_detail)
    for s, (fo, fi, reps) in sorted(learned.items()):
        print("%-8s folders %s; files %s; %d replies%s" % (s, fo or "-", fi or "-", len(reps), "" if reps else " (no path in the prompt)"))
    if args.out_learned:
        os.makedirs(args.out_learned, exist_ok=True)
        for s, (fo, fi, reps) in learned.items():
            with open(os.path.join(args.out_learned, s + ".json"), "w", encoding="utf-8") as f:
                json.dump({"sample": s, "learner": "contract", "folders": fo, "files": fi,
                           "replies": [{"text": t, "kind": "text", "why": n} for n, t in reps]}, f, indent=1, ensure_ascii=False)
    if args.out_replies:
        items = []
        for s, (fo, fi, reps) in sorted(learned.items()):
            items += [{"name": n, "lines": [line_for_script(t)]} for n, t in reps]
        with open(args.out_replies, "w", encoding="utf-8") as f:
            json.dump(items, f, indent=1, ensure_ascii=False)
        print("wrote", args.out_replies, "(%d reply scripts)" % len(items))


if __name__ == "__main__":
    main()

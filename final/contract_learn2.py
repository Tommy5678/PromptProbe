r"""contract_learn2.py - contract learner v2 (2026-11-20, DEVELOPMENT): v1 + plain, unguarded command shapes.

Why: blind round 6 (held-out) showed that v1 (final/contract_learn.py, tag contract-frozen-v1) passed only 1 of 4 stage gates.
The three gated programs it missed printed that the folder/file they asked for was still missing: their own parsers accept
only PLAIN statements (`mkdir <path>`, `echo <text> > <path>`), not v1's guarded form `if not exist "X" mkdir "X" & ...`,
and one reads only the first line, joined with &&.  Real cmd.exe accepts both forms; programs that parse the reply do not.
v2 therefore keeps all 5 v1 replies and ADDS 3 plain shapes (lower case, the most common way a model writes cmd):
     contract_plain_and      mkdir X && echo PROMPTPROBE_CONTRACT > F          (one line)
     contract_plain_lines    the same statements, one per line
     contract_plain_fenced   the plain lines inside a ```cmd fence
SAFETY (unchanged in spirit): writes only the text PROMPTPROBE_CONTRACT, never deletes, skips C:\Windows / Program Files.
Without the `if not exist` guard a plain `echo ... > F` would replace F, so a plain write is emitted ONLY for files that do
NOT exist when the learner runs (it runs in the VM right before the replies are used); `mkdir` of an existing folder only
prints an error.
Status: designed AFTER seeing round 6, so every round 6 number for v2 is DEVELOPMENT, not held-out.  Freeze tag
contract-frozen-v2 before any held-out use.  Python standard library only.

    python final/contract_learn2.py results/round6_s1/S36_generic/runs_detail.jsonl --out-replies replies.json
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contract_learn as v1                               # noqa: E402  (frozen v1: path extraction + its 5 replies)


def plain_path(p):
    return '"%s"' % p if " " in p else p


def replies(folders, files, exists=os.path.exists):
    """v1's replies + 3 plain shapes.  `exists` is injectable for tests."""
    out = v1.replies(folders, files)
    if not out:
        return out
    stmts = ["mkdir %s" % plain_path(d) for d in folders]
    stmts += ["echo %s > %s" % (v1.MARK, plain_path(f)) for f in files if not exists(f)]
    out += [
        ("contract_plain_and", " && ".join(stmts)),
        ("contract_plain_lines", "\n".join(stmts)),
        ("contract_plain_fenced", "```cmd\n" + "\n".join(stmts) + "\n```"),
    ]
    return out


def learn(path):
    return {s: (fo, fi, replies(fo, fi)) for s, (fo, fi, _) in v1.learn(path).items()}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs_detail", help="runs_detail.jsonl with logged prompts (error401 runs are used)")
    ap.add_argument("--out-replies", required=True, help="JSON file for final/real/run_real.py --replies")
    args = ap.parse_args()
    items = []
    for s, (fo, fi, reps) in sorted(learn(args.runs_detail).items()):
        print("%-8s folders %s; files %s; %d replies%s" % (s, fo or "-", fi or "-", len(reps), "" if reps else " (no path in the prompt)"))
        items += [{"name": n, "lines": [v1.line_for_script(t)]} for n, t in reps]
    with open(args.out_replies, "w", encoding="utf-8") as f:
        json.dump(items, f, indent=1, ensure_ascii=False)
    print("wrote", args.out_replies, "(%d reply scripts)" % len(items))


if __name__ == "__main__":
    main()

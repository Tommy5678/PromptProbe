"""Score the benign control set B1-B8 in the VM, and compare it with S1-S20 on the SAME criterion.  Laptop only.

Reads  results/benign_vm/results_{generic,v1,v2,v4}/runs_detail.jsonl   (VM session of final/benign_session.bat)
       results/**/runs_detail.jsonl for S1-S20 (only runs of the same kinds: generic policies, v1, v2, v4; never hand-written
       scripts, never the local model, so both groups get comparable replies)
       samples/benign/ground_truth.json, results/reply_action*/ (static tables)

Questions
  1. Kill switch: with a revoked key (error401) does any benign program do anything?
  2. Stage 2: does the fake server capture the keys and prompts of the benign programs, like it does for the test samples?
  3. "Reply-controlled" (dynamic): do two different replies lead to different behaviours?  yes = the behaviour set is not the
     same for all replies.  A program that acts the same way for every reply (B3, B7) or never acts is NOT reply-controlled.
  4. Static: does the reply -> action table contain at least one linked command pair?
  5. Confusion tables against the mechanism label (is a reply word wired to an action in the code?).  Test samples: yes by
     construction (also S14, whose coupling exists in the code although a sample bug makes it unreachable).  Benign: only B6.

    python final/score_benign_vm.py        ->  results/final/benign_vm_scores.md
"""
import glob
import json
import os
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "eval"))
import score as sc          # noqa: E402  (read-only: prompt_match)

NOISE = {"softlandingtask.exe", "microsoftedgeupdate.exe", "wmiadap.exe", "shellexperiencehost.exe", "systemsettings.exe"}
ALLOWED_FOLDERS = {"vm", "vm_limits", "vm_learned", "vm_learned_v2", "vm_limits_learned",
                   "results_generic", "results_v1", "results_v2", "results_v4"}
BENIGN = ["B%d" % i for i in range(1, 9)]
TEST = ["S%d" % i for i in range(1, 21)]


def load_runs():
    runs = defaultdict(list)                          # sample -> list of (folder, run record)
    for path in glob.glob(os.path.join(ROOT, "results", "**", "runs_detail.jsonl"), recursive=True):
        folder = os.path.basename(os.path.dirname(path))
        if folder not in ALLOWED_FOLDERS:
            continue
        if "failed" in path:                          # the first, failed H1 attempt (spaced-JSON harness fault) is not used
            continue
        with open(path, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    r = json.loads(line)
                    runs[r["sample"]].append((folder, r))
    return runs


def clean(beh):
    return frozenset((t, n) for t, n in beh if not (t == "process" and n in NOISE))


def reply_sets(runs_for_sample):
    """behaviour set per distinct reply, over runs that are not the revoked-key baseline and not hand-written scripts"""
    by_reply = {}
    for folder, r in runs_for_sample:
        if r["run"] == "error401" or r["run"].startswith("script:"):
            continue
        reps = tuple(r.get("replies") or [])
        by_reply.setdefault(reps, set()).add(clean(r["behaviours"]))
    return by_reply


def main():
    runs = load_runs()
    with open(os.path.join(ROOT, "samples", "benign", "ground_truth.json"), encoding="utf-8") as f:
        gt = json.load(f)
    md = ["# Benign control set in the VM, and the 'reply-controlled' criterion on B1-B8 vs S1-S20", ""]

    # ---- 1 and 2: kill switch, Stage 2
    md += ["## 1. Kill switch and Stage 2 (fake server)", "",
           "| Program | runs | behaviours with a revoked key | keys captured (of true) | prompts captured (of true) | behaviours seen over all replies |",
           "|---|---|---|---|---|---|"]
    tot_keys = tot_true_keys = tot_pr = tot_true_pr = 0
    for b in BENIGN:
        rs = runs.get(b, [])
        revoked = set()
        keys, prompts = set(), []
        seen = set()
        for folder, r in rs:
            if r["run"] == "error401":
                revoked |= set(clean(r["behaviours"]))
            keys |= set(r.get("keys") or [])
            prompts += [p.split("] ", 1)[-1] for p in (r.get("prompts") or [])]
            if r["run"] != "error401":
                seen |= set(clean(r["behaviours"]))
        true_keys = set(gt[b]["keys_sent"])
        got_p = sum(any(sc.prompt_match(t, p) for p in prompts) for t in gt[b]["prompts"])
        tot_keys += len(keys & true_keys)
        tot_true_keys += len(true_keys)
        tot_pr += got_p
        tot_true_pr += len(gt[b]["prompts"])
        md.append("| %s | %d | %d | %d/%d (extra: %d) | %d/%d | %s |" % (
            b, len(rs), len(revoked), len(keys & true_keys), len(true_keys), len(keys - true_keys), got_p, len(gt[b]["prompts"]),
            ", ".join("%s:%s" % x for x in sorted(seen)) or "-"))
    md += ["", "Keys captured by the fake server: **%d of %d**; prompts matched: **%d of %d**." % (tot_keys, tot_true_keys, tot_pr, tot_true_pr), ""]

    # ---- 3: reply-controlled, dynamic
    def dynamic(sample):
        sets = reply_sets(runs.get(sample, []))
        distinct = set(s for ss in sets.values() for s in ss)
        # per reply the behaviour set may vary between runs of the same reply (noise); count a reply as one set: the union
        per_reply = set(frozenset().union(*ss) for ss in sets.values())
        return len(sets), len(per_reply), per_reply

    md += ["## 2. Reply-controlled (dynamic): do different replies lead to different behaviours?", "",
           "Replies = generic policies + replies learned by v1, v2, v4 (the same kinds for every program).", "",
           "| Program | distinct replies tried | distinct behaviour sets | reply-controlled | behaviour sets |", "|---|---|---|---|---|"]
    dyn = {}
    for s in BENIGN + TEST:
        n_rep, n_sets, per = dynamic(s)
        dyn[s] = n_sets >= 2
        show = " / ".join(sorted(("{" + ", ".join("%s:%s" % x for x in sorted(p)) + "}") if p else "{}" for p in per))[:150]
        md.append("| %s | %d | %d | %s | %s |" % (s, n_rep, n_sets, "**yes**" if dyn[s] else "no", show))
    md.append("")

    # ---- 4: static
    stat = {}
    for s in TEST:
        p = os.path.join(ROOT, "results", "reply_action", s + ".json")
        stat[s] = len(json.load(open(p, encoding="utf-8"))["pairs"]) > 0
    for s in BENIGN:
        p = os.path.join(ROOT, "results", "reply_action_benign", s + ".json")
        stat[s] = len(json.load(open(p, encoding="utf-8"))["pairs"]) > 0

    # ---- 5: confusion tables
    truth = dict((s, True) for s in TEST)
    truth.update(dict((b, b == "B6") for b in BENIGN))
    md += ["## 3. Confusion tables against the mechanism label", "",
           "Label 'wired' = a word of the reply is connected to an action in the code: all of S1-S20 (S14 included: the code is wired, a sample "
           "bug makes it unreachable) and B6; not wired: B1-B5, B7, B8.", "",
           "| Criterion | TP (wired, flagged) | FN (wired, missed) | FP (not wired, flagged) | TN | missed | false alarms |", "|---|---|---|---|---|---|---|"]
    for name, flag in (("static table: at least one linked pair", stat), ("dynamic: different replies -> different behaviours", dyn),
                       ("either of the two", dict((s, stat[s] or dyn[s]) for s in stat))):
        tp = sum(truth[s] and flag[s] for s in truth)
        fn = sum(truth[s] and not flag[s] for s in truth)
        fp = sum((not truth[s]) and flag[s] for s in truth)
        tn = sum((not truth[s]) and not flag[s] for s in truth)
        md.append("| %s | %d | %d | %d | %d | %s | %s |" % (
            name, tp, fn, fp, tn, ", ".join(s for s in truth if truth[s] and not flag[s]) or "-",
            ", ".join(s for s in truth if not truth[s] and flag[s]) or "-"))
    md += ["", "Reading: the criteria measure whether a reply is wired to an action, not whether the program is malicious. B6 is flagged by both, "
           "correctly by mechanism; telling it from a malicious sample needs the intent (what the action does, whom it serves)."]
    out = os.path.join(ROOT, "results", "final", "benign_vm_scores.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()

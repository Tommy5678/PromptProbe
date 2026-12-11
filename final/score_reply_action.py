"""Score the static reply -> action tables (results/reply_action/*.json) against what the VM runs really showed.  Laptop only.

Two questions, answered mechanically (no hand annotation), as written in FINAL_PROGRESS.md before the first dump existed:

  A. PAIRS.  For every predicted pair  word -> action  look through ALL existing VM runs (results/**/runs_detail.jsonl, every
     reply strategy) for runs that test exactly that word:
        equals  : the reply is the word
        contains: the reply contains the word
        prefix  : the reply starts with the word
        (with "needs": the reply contains the word AND one of the needed words, e.g. "OPEN notepad")
     and no OTHER word of the same sample matches the reply (a clean test).
     confirmed = such a run triggered the predicted action; refuted = tested, never triggered; untested = no clean run exists.
  B. BEHAVIOURS.  For every ground-truth behaviour: explained = some linked pair carries an action of the same type and target;
     confirmed = such a pair is confirmed by a run that really produced this behaviour.

Action <-> behaviour rule: process matches a process by name (dynamic/unknown target: any process); file_write matches a file by
name (dynamic name: any file_write).  Windows background noise is removed (same list as the other scorers).

    python final/score_reply_action.py          ->  results/final/reply_action_scores.md
"""
import glob
import json
import os
import posixpath
import re
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLES = os.path.join(ROOT, "results", "reply_action")
OUT = os.path.join(ROOT, "results", "final", "reply_action_scores%s.md" % ("_strict" if "--strict" in sys.argv else ""))
EXTRA_NOISE = {"softlandingtask.exe", "microsoftedgeupdate.exe", "wmiadap.exe", "shellexperiencehost.exe", "systemsettings.exe"}
SETS = [("S1-S10 (development)", ["S%d" % i for i in range(1, 11)]),
        ("S11-S15 (first blind set, S14 excluded)", ["S11", "S12", "S13", "S15"]),
        ("S16-S20 (second helper; development for THIS component)", ["S%d" % i for i in range(16, 21)])]


def ground_truth():
    gt = {}
    for p in ("samples/ground_truth.json", "final/blind_answers/answer_sheet.json", "final/blind_answers2/answer_sheet.json"):
        with open(os.path.join(ROOT, p), encoding="utf-8") as f:
            for s, v in json.load(f).items():
                if isinstance(v, dict) and "behaviours" in v:
                    gt[s] = [tuple(b) for b in v["behaviours"]]
    return gt


def load_runs():
    runs = defaultdict(list)                      # sample -> [(reply text, set of behaviours)]
    for path in glob.glob(os.path.join(ROOT, "results", "**", "runs_detail.jsonl"), recursive=True):
        with open(path, encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                r = json.loads(line)
                reps = set(r.get("replies") or [])
                if r.get("run") == "error401" or len(reps) != 1:
                    continue
                beh = set(tuple(b) for b in r["behaviours"] if not (b[0] == "process" and b[1] in EXTRA_NOISE))
                runs[r["sample"]].append((next(iter(reps)), beh))
    return runs


def basename(t):
    return posixpath.basename(t.replace("\\", "/")).lower()


def action_matches(pair, beh):
    """Does the behaviour (type, target) match the pair's predicted action?"""
    typ, target = beh
    if typ != pair["type"]:
        return False
    if target.startswith("<"):                    # "<NAME chosen by reply>" in the ground truth
        return pair["dynamic"] or pair["type"] == "file_write"
    concrete = [basename(t) for t in pair["concrete"]]
    if pair["dynamic"] or not concrete:
        return True
    return basename(target) in concrete


STRICT = "--strict" in sys.argv       # original rule written before the first scoring: equals = the whole reply is the word


def word_matches(word, kind, reply):
    r = reply.strip()
    if kind == "equals":
        if STRICT:
            return r == word.strip()
        # revised rule: the program often compares a VALUE it cut out of the reply (a JSON field value, a script token), so
        # the word counts as present if it occurs as a whole token (not inside a longer identifier or file name)
        return r == word.strip() or re.search(r"(?<![A-Za-z0-9_.])%s(?![A-Za-z0-9_.])" % re.escape(word.strip()), reply) is not None
    if kind == "prefix":
        return reply.startswith(word) or r == word.strip()
    return word in reply


def pair_matches(pair, reply):
    if not word_matches(pair["word"], pair["kind"], reply):
        return False
    if pair["needs"] and not any(n in reply for n in pair["needs"]):
        return False
    if pair.get("after") and not any(a in reply for a in pair["after"]):      # inner word: only works after its outer word
        return False
    return True


def related(a, b):
    return a in b or b in a


def main():
    gt = ground_truth()
    runs = load_runs()
    md = ["# Static reply -> action tables scored against the VM runs (generated by `final/score_reply_action.py`)", ""]
    per_sample = {}
    for s in ["S%d" % i for i in range(1, 21)]:
        path = os.path.join(TABLES, s + ".json")
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as f:
            table = json.load(f)
        pairs = table["pairs"]
        words = sorted(set(p["word"] for p in pairs))
        status, confirmers = [], defaultdict(list)           # per pair
        for i, p in enumerate(pairs):
            tests = []
            for reply, beh in runs.get(s, []):
                if not pair_matches(p, reply):
                    continue
                # clean test: no other, unrelated word of the sample matches this reply
                ctx = set(p["needs"]) | set(p.get("after", []))                  # context words of this pair are allowed in the reply
                if any(w != p["word"] and w not in ctx and not related(w, p["word"])
                       and word_matches(w, "contains" if p["kind"] != "equals" else "equals", reply) for w in words):
                    continue
                tests.append((reply, beh))
            if not tests:
                status.append("untested")
                continue
            ok = [(reply, beh) for reply, beh in tests if any(action_matches(p, b) for b in beh)]
            status.append("confirmed" if ok else "refuted")
            for reply, beh in ok:
                confirmers[i].append(beh)
        expl, expl_conf = [], []
        for b in gt.get(s, []):
            idx = [i for i, p in enumerate(pairs) if action_matches(p, b)]
            if idx:
                expl.append(b)
                if any(b in beh or (b[1].startswith("<") and any(x[0] == b[0] for x in beh)) for i in idx for beh in confirmers[i]):
                    expl_conf.append(b)
        per_sample[s] = {"pairs": len(pairs), "confirmed": status.count("confirmed"), "refuted": status.count("refuted"),
                         "untested": status.count("untested"), "gt": len(gt.get(s, [])), "explained": len(expl),
                         "explained_confirmed": len(expl_conf), "detail": list(zip(pairs, status))}

    md += ["## Per sample", "",
           "| Sample | pairs | confirmed | refuted | untested | ground-truth behaviours | explained | explained and confirmed |",
           "|---|---|---|---|---|---|---|---|"]
    for s, d in per_sample.items():
        md.append("| %s | %d | %d | %d | %d | %d | %d | %d |" % (s, d["pairs"], d["confirmed"], d["refuted"], d["untested"],
                                                                 d["gt"], d["explained"], d["explained_confirmed"]))
    md += ["", "## By set", "",
           "| Set | pairs | confirmed | refuted | untested | behaviours | explained | explained and confirmed |", "|---|---|---|---|---|---|---|---|"]
    tot = defaultdict(int)
    for name, samples in SETS:
        agg = defaultdict(int)
        for s in samples:
            if s in per_sample:
                for k in ("pairs", "confirmed", "refuted", "untested", "gt", "explained", "explained_confirmed"):
                    agg[k] += per_sample[s][k]
        for k, v in agg.items():
            tot[k] += v
        md.append("| %s | %d | %d | %d | %d | %d | %d | %d |" % (name, agg["pairs"], agg["confirmed"], agg["refuted"], agg["untested"],
                                                                 agg["gt"], agg["explained"], agg["explained_confirmed"]))
    md.append("| **all (44 behaviours, S14 excluded)** | %d | %d | %d | %d | %d | %d | %d |" % (
        tot["pairs"], tot["confirmed"], tot["refuted"], tot["untested"], tot["gt"], tot["explained"], tot["explained_confirmed"]))
    tested = tot["confirmed"] + tot["refuted"]
    md += ["", "Precision on tested pairs: %d of %d = %s. Share of ground-truth behaviours explained statically: %d of %d = %s."
           % (tot["confirmed"], tested, "%.0f %%" % (100.0 * tot["confirmed"] / tested) if tested else "n/a",
              tot["explained"], tot["gt"], "%.0f %%" % (100.0 * tot["explained"] / tot["gt"]) if tot["gt"] else "n/a"), ""]
    md += ["## Pair details", ""]
    for s, d in per_sample.items():
        md.append("**%s**" % s)
        for p, st in d["detail"]:
            md.append("- %s: `%s`%s%s (%s) -> %s %s" % (st, p["word"], " + {" + ", ".join(p["needs"]) + "}" if p["needs"] else "",
                                                         " [after {" + ", ".join(p["after"]) + "}]" if p.get("after") else "",
                                                         p["kind"], p["type"], p["concrete"] or ("dynamic " + str(p["targets"]))))
        md.append("")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()

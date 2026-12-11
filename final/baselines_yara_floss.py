"""Two real baselines next to PromptProbe: YARA key rules and FLOSS (+ the same regexes), on S1-S25 and B9-B12, -O0 and -O2.

Why: until now the "current practice" baseline was our own `strings` + regex script (extractor/baseline_strings.py).  A reviewer
will ask "why not YARA, why not FLOSS?".  So both are run for real:
  YARA key rules   yara-python 4.5, one rule per provider key shape (sk-ant-, sk-/sk-proj-, AIza, hf_), ascii and wide; every match is
                   reported as "sent" (a rule cannot tell a decoy from a used key).  YARA only reports keys, so only the key columns count.
  FLOSS + regex    FLOSS 3.2.0 (static, stack, tight and emulated-decoded strings, `floss -j`, run in its own venv; it emulates code,
                   it never runs the sample natively), all its strings fed through extractor/patterns.py (same regexes as the strings baseline).
  strings + regex  our earlier baseline (extractor/baseline_strings.py), recomputed here for S21-S25 / B9-B12 and both builds.
  IDA, IDA + decoders, dynamic, static + dynamic    as in final/compare_static.py (same functions are imported, not copied).
Scoring: the frozen eval/score.py (TP/FN/FP of the sent keys, prompts, "works" = keys + endpoints + models).
Groups: DEV S1-S15 | HELD-OUT S16-S20 | ROUND 3 S21-S25 + B9-B12 at -O0 (held-out static part) | ROUND 3 at -O2 -s (ablation)
        | ROUND 4 S26-S30 + B13-B15 at -O0 and at -O2 -s (blind; baselines added after the round was scored).
S24 note: its key comes from an environment variable (the sheet lists none, F1 counts 12 keys without it); the wire sees the harness key,
which is removed from the dynamic summary here so it is not counted as a false positive.

    python final/baselines_yara_floss.py     ->  results/final/baselines_yara_floss.md   (needs results/baseline_floss/{O0,O2,R4O0,R4O2}/*.json)
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "eval"))
sys.path.insert(0, os.path.join(ROOT, "extractor"))
import compare_static as cs            # noqa: E402  (read only: with_blob, dynamic, load_first, union)
import score as sc                     # noqa: E402  (frozen scorer)
import baseline_strings as bs          # noqa: E402  (our strings + regex baseline)
import patterns                        # noqa: E402
import yara                            # noqa: E402

HARNESS_KEY_S24 = "AIzaKCL3ij2wQLJsHst2HWuu7Ehy8HdlpDQMEMX"
EMPTY = {"keys_sent": [], "hosts": [], "paths": [], "models": [], "prompts": []}
METHODS = ["YARA keys", "strings+regex", "FLOSS+regex", "IDA", "IDA+decoders", "dynamic", "static+dynamic"]

RULES = r"""
rule key_anthropic { strings: $k = /sk-ant-[A-Za-z0-9_\-]{20,}/ ascii wide  condition: any of them }
rule key_openai    { strings: $k = /sk-(proj-)?[A-Za-z0-9_\-]{20,}/ ascii wide  condition: any of them }
rule key_gemini    { strings: $k = /AIza[0-9A-Za-z_\-]{35}/ ascii wide  condition: any of them }
rule key_hf        { strings: $k = /hf_[A-Za-z0-9]{30,}/ ascii wide  condition: any of them }
"""
YARA = yara.compile(source=RULES)


def yara_keys(path):
    keys = set()
    for m in YARA.match(path):
        for s in m.strings:
            for inst in s.instances:
                d = inst.matched_data
                keys.add(d.decode("utf-16le") if b"\x00" in d else d.decode("ascii", "replace"))
    return dict(EMPTY, keys_sent=sorted(keys))


def floss_regex(path):
    """all FLOSS strings -> same pattern analysis as the strings baseline; None if FLOSS has not produced a file"""
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    strs = []
    for kind in ("static_strings", "stack_strings", "tight_strings", "decoded_strings"):
        strs += [x["string"] for x in d["strings"].get(kind, [])]
    keys, hosts, paths, models, prompts = {}, set(), set(), set(), []
    for s in strs:
        a = patterns.analyse_string(s)
        for prov, k in a["keys"]:
            keys[k] = prov
        hosts.update(a["hosts"])
        paths.update(a["paths"])
        models.update(a["models"])
        if a["prompt"] and s not in prompts:
            prompts.append(s)
    return {"keys_sent": sorted(keys), "hosts": sorted(hosts), "paths": sorted(paths), "models": sorted(models), "prompts": prompts}


def exe_path(s):
    n = int(s[1:])
    if s[0] == "B" or n >= 21:
        return os.path.join(ROOT, "samples", "round3", "bin", s + ".exe")
    sub = "bin" if n <= 10 else ("blind/bin" if n <= 15 else "blind2/bin")
    return os.path.join(ROOT, "samples", *sub.split("/"), s + ".exe")


def main():
    gt = {}
    for p in (os.path.join(ROOT, "samples", "ground_truth.json"), os.path.join(ROOT, "final", "blind_answers", "answer_sheet.json"),
              os.path.join(ROOT, "final", "blind_answers2", "answer_sheet.json"), os.path.join(ROOT, "final", "blind_answers3", "answer_sheet.json"),
              os.path.join(ROOT, "final", "blind_answers4", "answer_sheet.json")):
        with open(p, encoding="utf-8") as f:
            gt.update({k: v for k, v in json.load(f).items() if isinstance(v, dict) and "keys_sent" in v})

    # dynamic summaries (one error401 run per sample) for -O0 (all earlier logs + round 3) and -O2
    base_logs = list(cs.LOGS)
    cs.LOGS = base_logs + glob.glob(os.path.join(ROOT, "results", "round3_vm", "*", "server_log.jsonl"))
    dyn0 = cs.dynamic()
    cs.LOGS = glob.glob(os.path.join(ROOT, "results", "round3_o2_vm", "*", "server_log.jsonl"))
    dyn2 = cs.dynamic()
    cs.LOGS = glob.glob(os.path.join(ROOT, "results", "round4_o0_vm", "*", "server_log.jsonl"))
    dyn4_0 = cs.dynamic()
    cs.LOGS = glob.glob(os.path.join(ROOT, "results", "round4_o2_vm", "*", "server_log.jsonl"))
    dyn4_2 = cs.dynamic()
    cs.LOGS = base_logs

    groups = [("DEV S1-S15", ["S%d" % i for i in range(1, 16)], "O0"), ("HELD-OUT S16-S20", ["S%d" % i for i in range(16, 21)], "O0"),
              ("ROUND 3 S21-S25 + B9-B12, -O0", ["S%d" % i for i in range(21, 26)] + ["B9", "B10", "B11", "B12"], "O0"),
              ("ROUND 3 at -O2 -s (ablation)", ["S%d" % i for i in range(21, 26)] + ["B9", "B10", "B11", "B12"], "O2"),
              ("ROUND 4 S26-S30 + B13-B15, -O0 (blind)", ["S%d" % i for i in range(26, 31)] + ["B13", "B14", "B15"], "R4O0"),
              ("ROUND 4 at -O2 -s (blind)", ["S%d" % i for i in range(26, 31)] + ["B13", "B14", "B15"], "R4O2")]
    md = ["# Real baselines (YARA key rules, FLOSS) next to PromptProbe, S1-S30 and B9-B15", "",
          "Cells: TP/FN/FP of the **sent API keys**, ✔ = exactly right (decoys reported as sent are FPs). Scorer: frozen `eval/score.py`. "
          "YARA reports keys only, so its prompts/works columns are empty by construction. S24 (key from the environment) is excluded from key "
          "counts as in F1. Rounds 3's static numbers: held-out for the table frozen at v5; the -O2 block is an ablation (not blind).", ""]
    missing = []
    for label, ids, build in groups:
        tot = {m: {"keys": [0, 0, 0], "prompts": [0, 0, 0], "works": 0, "ok": 0, "n": 0} for m in METHODS}
        rows = []
        for s in ids:
            n = int(s[1:])
            if build in ("R4O0", "R4O2"):
                b4 = build[2:].lower()
                exe = os.path.join(ROOT, "samples", "round4", "bin_" + build[2:], s + ".exe")
                ida_dir, blob_dir, dyn = "extract_round4_" + b4, "blob_round4_" + b4, (dyn4_0 if b4 == "o0" else dyn4_2)
            elif build == "O2":
                exe = os.path.join(ROOT, "samples", "round3", "bin_O2", s + ".exe")
                ida_dir, blob_dir, dyn = "extract_round3_o2", "blob_round3_o2", dyn2
            elif s[0] == "B" or n >= 21:
                exe = os.path.join(ROOT, "samples", "round3", "bin", s + ".exe")
                ida_dir, blob_dir, dyn = "extract_round3", "blob_round3", dyn0
            else:
                exe = exe_path(s)
                ida_dir = "extract" if n <= 10 else ("extract_blind" if n <= 15 else "extract_heldout")
                blob_dir = "blob_dev" if n <= 15 else "blob_heldout"
                dyn = dyn0
            ida = cs.load_first([os.path.join(ROOT, "results", ida_dir)], s)
            blob = cs.load_first([os.path.join(ROOT, "results", blob_dir)], s)
            floss = floss_regex(os.path.join(ROOT, "results", "baseline_floss", build, s + ".json"))
            if floss is None:
                missing.append("%s/%s" % (build, s))
                floss = EMPTY
            d = json.loads(json.dumps(dyn.get(s, EMPTY)))
            if s == "S24":
                d["keys_sent"] = [k for k in d["keys_sent"] if k != HARNESS_KEY_S24]
            summ = {"YARA keys": yara_keys(exe), "strings+regex": bs.analyse(exe)["summary"], "FLOSS+regex": floss,
                    "IDA": ida["summary"], "IDA+decoders": cs.with_blob(ida, blob), "dynamic": d}
            summ["static+dynamic"] = cs.union(summ["IDA+decoders"], summ["dynamic"])
            cells = []
            for m in METHODS:
                res, works, _, _ = sc.score_sample(gt[s], summ[m])
                t = tot[m]
                for i in range(3):
                    t["keys"][i] += res["keys_sent"][i]
                    t["prompts"][i] += res["prompts"][i]
                ok = res["keys_sent"][1] == 0 and res["keys_sent"][2] == 0
                t["ok"] += int(ok)
                t["works"] += int(works)
                t["n"] += 1
                cells.append("%d/%d/%d" % res["keys_sent"] + (" ✔" if ok else ""))
            rows.append("| %s | %d | %s |" % (s, len(gt[s]["keys_sent"]), " | ".join(cells)))
        md += ["## " + label, "", "| Sample | sent keys | " + " | ".join(METHODS) + " |", "|---|---|" + "---|" * len(METHODS)] + rows + [""]
        md += ["| Method | keys TP/FN/FP | samples with exactly the right keys | prompts TP/FN/FP | samples that 'work' |", "|---|---|---|---|---|"]
        for m in METHODS:
            t = tot[m]
            if m == "YARA keys":
                md.append("| %s | %d/%d/%d | %d of %d | - | - |" % (m, *t["keys"], t["ok"], t["n"]))
            else:
                md.append("| %s | %d/%d/%d | %d of %d | %d/%d/%d | %d of %d |" % (m, *t["keys"], t["ok"], t["n"], *t["prompts"], t["works"], t["n"]))
        md.append("")
    if missing:
        md += ["**FLOSS output missing for:** %s (counted as nothing found; re-run before using these numbers).\n" % ", ".join(missing)]
    out = os.path.join(ROOT, "results", "final", "baselines_yara_floss.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()

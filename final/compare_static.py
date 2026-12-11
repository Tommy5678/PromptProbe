"""Baselines vs PromptProbe stages on ALL 20 samples (what was found in the binary / on the wire).

Methods (every one is turned into the same "summary" layout and scored by the frozen eval/score.py rules):
  strings+regex   extractor/baseline_strings.py: `strings` + the key/host/model patterns.  This is also what a key-prefix
                  YARA rule (SentinelLabs-style key hunting) finds: every key-shaped string, reported as "sent".
  IDA             Stage 1, data-flow extractor on the lab server (results/extract*, unchanged since the midpoint).
  IDA+decoders    Stage 1 + extractor/blob_decode.py (v4 static decoders; keys that code refers to + decoded prompts).
  dynamic         Stage 2: what the fake LLM server saw on the wire (all VM runs), keys, hosts, paths, models, prompts.
  static+dynamic  union of IDA+decoders and dynamic.
Split: DEV = S1-S15 (the decoders were tuned on S12-S15), HELD-OUT = S16-S20 (tool frozen before they were opened).

    python final/compare_static.py     ->  results/final/compare_static.md
"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "eval"))
import score as sc          # noqa: E402

GT_FILES = [os.path.join(ROOT, "samples", "ground_truth.json"), os.path.join(ROOT, "final", "blind_answers", "answer_sheet.json"),
            os.path.join(ROOT, "final", "blind_answers2", "answer_sheet.json")]
IDA_DIRS = [os.path.join(ROOT, "results", d) for d in ("extract", "extract_blind", "extract_heldout")]
BLOB_DIRS = [os.path.join(ROOT, "results", d) for d in ("blob_dev", "blob_heldout")]
BASE_DIR = os.path.join(ROOT, "results", "baseline")
LOGS = ([os.path.join(ROOT, "results", d, "server_log.jsonl") for d in ("vm", "vm_learned", "vm_learned_v2", "vm_limits")]
        + glob.glob(os.path.join(ROOT, "results", "blind_vm", "*", "server_log.jsonl"))
        + glob.glob(os.path.join(ROOT, "results", "heldout_vm", "*", "server_log.jsonl")))


def load_first(dirs, s):
    for d in dirs:
        p = os.path.join(d, s + ".json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                return json.load(f)
    return None


def with_blob(ida, blob):
    new = json.loads(json.dumps(ida["summary"]))
    for b in (blob or {}).get("blobs", []):
        for k in b["kinds"].get("keys", []):
            if b["referenced"] and k not in new["keys_sent"]:
                new["keys_sent"].append(k)
        if b["kinds"].get("prompt") and b["text"] not in new["prompts"]:
            new["prompts"].append(b["text"])
    return new


def dynamic():
    """ONE run per sample: the first run of the sample with the revoked key (error401), as an analyst would get from a single
    sandbox run.  Samples without such a run in the logs fall back to their first logged run."""
    out = {}
    first = {}
    recs = []
    for p in LOGS:
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                s = r["tag"].split("__")[0]
                if r["tag"].endswith("__error401"):
                    first.setdefault(s, (p, r["tag"]))
                recs.append((p, r))
    for p, r in recs:
        s = r["tag"].split("__")[0]
        if (p, r["tag"]) != first.get(s, (p, r["tag"])):
            continue
        if True:
            if True:
                d = out.setdefault(s, {"keys_sent": [], "hosts": [], "paths": [], "models": [], "prompts": []})
                for field, v in (("keys_sent", r.get("api_key")), ("hosts", r.get("host")), ("paths", r.get("path")), ("models", r.get("model"))):
                    if v and v not in d[field]:
                        d[field].append(v)
                for pr in r.get("prompts", []):
                    t = pr.split("] ", 1)[1] if pr.startswith("[") and "] " in pr else pr
                    if t and t not in d["prompts"]:
                        d["prompts"].append(t)
    return out


def union(a, b):
    out = json.loads(json.dumps(a))
    for k, v in b.items():
        if isinstance(v, list):
            for x in v:
                if x not in out.setdefault(k, []):
                    out[k].append(x)
    return out


def main():
    gt = {}
    for p in GT_FILES:
        with open(p, encoding="utf-8") as f:
            gt.update({k: v for k, v in json.load(f).items() if isinstance(v, dict) and "keys_sent" in v})
    dyn = dynamic()
    methods = ["strings+regex", "IDA", "IDA+decoders", "dynamic", "static+dynamic"]
    tot = {(m, g): {"keys": [0, 0, 0], "prompts": [0, 0, 0], "works": 0, "n": 0, "keys_ok": 0}
           for m in methods for g in ("DEV", "HELD")}
    rows = []
    for s in sorted(gt, key=sc.sample_key):
        grp = "HELD" if sc.sample_key(s) >= 16 else "DEV"
        ida = load_first(IDA_DIRS, s)
        base = load_first([BASE_DIR], s)
        blob = load_first(BLOB_DIRS, s)
        summ = {"strings+regex": base["summary"], "IDA": ida["summary"], "IDA+decoders": with_blob(ida, blob),
                "dynamic": dyn.get(s, {"keys_sent": [], "hosts": [], "paths": [], "models": [], "prompts": []})}
        summ["static+dynamic"] = union(summ["IDA+decoders"], summ["dynamic"])
        cells = []
        for m in methods:
            res, works, _, _ = sc.score_sample(gt[s], summ[m])
            t = tot[(m, grp)]
            for i in range(3):
                t["keys"][i] += res["keys_sent"][i]
                t["prompts"][i] += res["prompts"][i]
            t["works"] += int(works)
            t["keys_ok"] += int(res["keys_sent"][1] == 0 and res["keys_sent"][2] == 0)
            t["n"] += 1
            cells.append("%d/%d/%d" % res["keys_sent"] + (" ✔" if res["keys_sent"][1] == 0 and res["keys_sent"][2] == 0 else ""))
        rows.append("| %s | %s | %s |" % (s, len(gt[s]["keys_sent"]) + len(gt[s].get("decoy_keys", [])) * 0, " | ".join(cells)))
    md = ["# Baselines vs PromptProbe stages on S1-S20 (static / wire extraction)", "",
          "Cells TP/FN/FP of the **sent API keys** (a decoy reported as sent is a FP); ✔ = exactly right.", "",
          "| Sample | sent keys | " + " | ".join(methods) + " |", "|---|---|" + "---|" * len(methods)] + rows
    for grp, label in (("DEV", "DEV S1-S15 (decoders tuned on S12-S15)"), ("HELD", "HELD-OUT S16-S20")):
        md += ["", "**%s**" % label, "", "| Method | keys TP/FN/FP | samples with exactly the right keys | prompts TP/FN/FP | samples that 'work' (keys+endpoints+models) |", "|---|---|---|---|---|"]
        for m in methods:
            t = tot[(m, grp)]
            md.append("| %s | %d/%d/%d | %d of %d | %d/%d/%d | %d of %d |" % (m, *t["keys"], t["keys_ok"], t["n"], *t["prompts"], t["works"], t["n"]))
    md += ["", "Notes: 'dynamic' prompts are the text as sent, so templates the sample fills at run time (S17 user message, S20 tag line, S12-style scrambled prompts) appear filled and count as misses plus false positives against the template in the answer sheet. "
           "The decoys of S16 (the retired key) and similar are never sent, so only the methods that look at what is really sent (data flow, wire) can leave them out."]
    out = os.path.join(ROOT, "results", "final", "compare_static.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()

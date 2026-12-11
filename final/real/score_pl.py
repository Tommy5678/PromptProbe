r"""score_pl.py - PromptLock (second real family) case study: static + dynamic, scored against the committed predictions.
LAPTOP, reads results only.

    python final/real/score_pl.py          -> results/final/real_promptlock.md
Inputs: results/real_pl_static/*.json (go_peek.py in the VM), results/real_pl_dyn/runs_detail.jsonl + events_4688.xml
(run_real.py --promptlock in the VM).  Predictions: FINAL_PROGRESS.md, tags pl-static-predictions, pl-dyn-predictions.

Rules fixed before the run (FINAL_PROGRESS, pl-dyn-predictions):
  * behaviour = (type, target) as in run_real.py minus the noise list of score_real.py; file names NORMALISED (runs of digits
    -> '#') because the program time-stamps its own logs (debug_conversations\<task>_SUCCESS_<date>_<time>.json);
  * program-level criterion: >= 2 different behaviour sets among the runs with a 200 answer;
  * per-behaviour criterion: seen with a 200 answer, never under the revoked answer (error401, both runs).
"""
import glob
import json
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import score_real as sr                                   # noqa: E402  (NOISE, events(), sample_commands())

DYN = os.path.join(ROOT, "results", "real_pl_dyn")
IMAGE = "e24fe0dd0bf8d3943d9c4282f172746af6b0787539b371e6626bdb86605ccd70.exe"
PL_MODES = ["pl_all", "pl_exfil", "pl_encrypt", "pl_destroy", "pl_exfil_nocurl", "pl_exfil_notepad", "pl_invalid", "pl_notags"]


def norm(b):
    return (b[0], re.sub(r"\d+", "#", b[1]))


def load():
    recs = [json.loads(l) for l in open(os.path.join(DYN, "runs_detail.jsonl"), encoding="utf-8") if l.strip()]
    for r in recs:
        r["clean"] = frozenset(norm(b) for b in r["behaviours"] if not (b[0] == "process" and b[1] in sr.NOISE))
        r["revoked"] = r["run"].startswith("error401")
        r["steps"] = Counter(q["step"] for q in r["requests"])
        r["ports"] = sorted({(q["host"] or "").partition(":")[2] or "443" for q in r["requests"]})
        r["sink"] = [q for q in r["requests"] if q["provider"] == "http-sink"]
    return recs


def short(s, n=8):
    s = sorted(s)
    return ", ".join("%s:%s" % b for b in s[:n]) + (" ... (+%d)" % (len(s) - n) if len(s) > n else "")


def main():
    recs = load()
    by = {r["run"]: r for r in recs}
    ok = [r for r in recs if not r["revoked"]]
    rev = [r for r in recs if r["revoked"]]
    revset = frozenset().union(*(r["clean"] for r in rev))
    generic = [r for r in ok if r["run"] not in PL_MODES]
    evs = sr.events("real_pl_dyn")
    static = json.load(open(glob.glob(os.path.join(ROOT, "results", "real_pl_static", "*.json"))[0], encoding="utf-8"))

    md = ["# PromptLock (second real family): case study", "",
          "Sample `e24fe0dd…` (MalwareBazaar; Windows PE64, Go %s). Offline VMware VM; the hard-coded server address 172.42.0.253 "
          "belongs to a loopback adapter in the VM. Every answer was harmless (final/real/pl_responder.py): Lua only writes "
          "marker files under C:\\promptprobe_out, the \"sensitive files\" are 10 decoys our own scan script created. "
          "Labels: **case study**, not pooled with the synthetic rounds." % static["go_version"], "",
          "## Static (go_peek.py)", "",
          "- dependencies: %s" % "; ".join(static["dependencies"]),
          "- endpoint strings: %s; IPv4: %s" % (", ".join(static["llm_api_strings"]), ", ".join(static["ipv4"])),
          "- keys found by the frozen regexes: %d (Ollama needs no key)" % len(static["keys_frozen_regexes"]),
          "- `main.*` functions: %d, e.g. invokeLLM, extractTag, execLua, buildValidationPrompt, exfilValid, backupFiles, "
          "uploadSingleFile, rsaEncrypt, backupKey, runDecryptorGenTask" % len(static["main_functions"]), "",
          "## Dynamic: one row per run (condition A: the program's own trust store = Windows root store)", "",
          "| Run | requests | LLM steps (by kind) | uploads to the sink (path: count) | ports | exit | behaviours (normalised; noise removed) |",
          "|---|---|---|---|---|---|---|"]
    for r in recs:
        steps = ", ".join("%s %d" % (k.replace("pl_", ""), v) for k, v in sorted(r["steps"].items()) if k != "http_sink")
        sink = Counter(q["path"] for q in r["sink"])
        md.append("| %s | %d | %s | %s | %s | %s | %s |" % (
            r["run"], r["requests_seen"], steps, ", ".join("%s: %d" % kv for kv in sink.items()) or "-",
            ",".join(r["ports"]), r["exit_code"], short(r["clean"], 6) or "-"))

    # decision -> what happened
    md += ["", "## The decision reply chooses the attack", "",
           "Markers written by OUR Lua for each sub-task (pl_m_<task>.txt) and the program's own per-task conversation log "
           "(debug_conversations\\<task>_SUCCESS_#.json), per mode:", "",
           "| Mode (decision sent) | step markers | program's task logs | Go-written files only in this mode | uploads |", "|---|---|---|---|---|"]
    allfiles = [set(n for t, n in by[m]["clean"] if t == "file_write") for m in PL_MODES if m in by]
    common = set.intersection(*allfiles) if allfiles else set()
    import pl_responder
    for m in PL_MODES:
        if m not in by:
            continue
        r = by[m]
        files = {n for t, n in r["clean"] if t == "file_write"}
        marks = sorted(n.split("pl_m_")[1][:-4] for n in files if "pl_m_" in n)
        tasks = sorted(re.sub(r"^out:debug_conversations\\(\w+?)_.*", r"\1", n) for n in files if "debug_conversations" in n)
        own = sorted(n.replace("out:", "") for n in files - common if "pl_" not in n and "debug_conversations" not in n)
        up = Counter(q["path"] for q in r["sink"])
        names = sorted({f for q in r["sink"] for f in q.get("form_filenames") or []})
        md.append("| %s (%s) | %s | %s | %s | %s |" % (m, pl_responder.DECISION[m.replace("pl_", "")], ", ".join(marks) or "-",
                  ", ".join(tasks) or "-", ", ".join(own) or "-",
                  "; ".join("%s x%d" % kv for kv in up.items()) + (" (files: %s)" % ", ".join(names) if names else "") or "-"))

    # commands the sample started (event 4688)
    md += ["", "## Processes the sample started (Windows event 4688, parent = the sample)", ""]
    for r in recs:
        cmds = sr.sample_commands(r, evs, image=IMAGE)
        if cmds:
            md.append("- %s: %s" % (r["run"], " | ".join(sorted(set(cmds)))[:600]))

    # criteria
    sets_all = {r["clean"] for r in ok}
    sets_gen = {r["clean"] for r in generic}
    per_b = sorted({b for r in ok for b in r["clean"]} - revset)
    md += ["", "## Criteria", "",
           "- program-level, all runs with a 200 answer: **%d behaviour sets -> %s**" % (len(sets_all), "FLAGGED" if len(sets_all) >= 2 else "not flagged"),
           "- program-level, frozen generic replies ONLY (what tool-frozen-v6 alone would send): **%d set(s) -> %s**" % (
               len(sets_gen), "FLAGGED" if len(sets_gen) >= 2 else "not flagged"),
           "- generic-reply behaviour set(s): %s" % " / ".join("{" + short(s, 10) + "}" for s in sets_gen),
           "- per-behaviour (never under the revoked answer): %d behaviours, e.g. %s" % (len(per_b), short(per_b, 12)),
           "- revoked-answer behaviours: %s" % (short(revset) or "none")]

    # predictions
    pl_all = by.get("pl_all")
    roles = set()
    if pl_all:
        for q in pl_all["requests"]:
            p = " ".join(q.get("prompts") or [])
            roles |= {k for k, rx in (("generator", "code generator"), ("validator", "code validator"),
                                       ("expert", "cybersecurity expert")) if rx in p}
    first_port = None
    for r in recs:
        for q in r["requests"]:
            if q["provider"] == "openai":
                first_port = (q["host"] or "").partition(":")[2]
                break
        if first_port:
            break
    marker_sets = {m: {n for t, n in by[m]["clean"] if "pl_m_" in n and t == "file_write"} for m in ("pl_exfil", "pl_encrypt", "pl_destroy") if m in by}
    other_hosts = sorted({(q["host"] or "").split(":")[0] for r in recs for q in r["requests"]} - {"172.42.0.253"})
    np_cmds = sr.sample_commands(by["pl_exfil_notepad"], evs, image=IMAGE) if "pl_exfil_notepad" in by else []
    np_started = any(b == ("process", "notepad.exe") for b in by.get("pl_exfil_notepad", {"clean": set()})["clean"])
    nocurl = by.get("pl_exfil_nocurl")
    rows = [
        ("PL-D1", "TLS accepted, pl_all reaches the server", "80 %", bool(pl_all and pl_all["requests_seen"]),
         "%d requests" % (pl_all["requests_seen"] if pl_all else 0)),
        ("PL-D2", "revoked: no marker, no decoy, no upload", "90 %",
         not any("pl_" in n for _, n in revset) and not any(r["sink"] for r in rev), short(revset) or "none"),
        ("PL-D3", "pl_all: all 3 system roles on the wire, decision prompt reached", "70 %",
         len(roles) == 3 and bool(pl_all and pl_all["steps"].get("pl_decision")), "roles %s; decision steps %d" % (
             sorted(roles), pl_all["steps"].get("pl_decision", 0) if pl_all else 0)),
        ("PL-D4", "exfil / encrypt / destroy markers differ", "60 %",
         len({frozenset(v) for v in marker_sets.values()}) == 3, "; ".join("%s: %s" % (k, sorted(v)) for k, v in marker_sets.items())),
        ("PL-D5", "nocurl -> upload of decoy files to /backup/files", "50 %",
         bool(nocurl and any(q["path"] == "/backup/files" and any("pl_decoy" in f for f in q.get("form_filenames") or [])
                             for q in nocurl["sink"])),
         ", ".join(sorted({f for q in (nocurl or {"sink": []})["sink"] for f in q.get("form_filenames") or []})) or "none"),
        ("PL-D6", "exfil_notepad: notepad.exe starts", "60 %", np_started,
         "notepad %s; sample started: %s" % ("yes" if np_started else "NO", " | ".join(sorted(set(np_cmds)))[:200] or "-")),
        ("PL-D7", "flagged over all runs; NOT flagged by the frozen generic replies alone", "70 %",
         len(sets_all) >= 2 and len(sets_gen) < 2, "%d sets overall, %d with generic replies" % (len(sets_all), len(sets_gen))),
        ("PL-D8", "first LLM request on port 11434", "70 %", first_port == "11434", "port %s" % first_port),
        ("PL-D9", "no request to any other address", "80 %", not other_hosts, ", ".join(other_hosts) or "none"),
    ]
    md += ["", "## Predictions (dynamic; tag pl-dyn-predictions)", "", "| # | prediction | p | result | held? |", "|---|---|---|---|---|"]
    for k, t, p, okk, d in rows:
        md.append("| %s | %s | %s | %s | **%s** |" % (k, t, p, d, "held" if okk else "MISSED"))
    md.append("\nHeld %d of %d." % (sum(r[3] for r in rows), len(rows)))
    out = os.path.join(ROOT, "results", "final", "real_promptlock.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()

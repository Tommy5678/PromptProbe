r"""score_loop.py - scores the CLOSED-LOOP VM sessions against the predictions committed before the runs (tag loop-predictions).

Input (copied from the VM): results/loop_pl (PromptLock), results/loop_lh (LameHug 766c), results/loop_ho (LameHug d6af),
and, when present, results/loop_r67/<program> (round 6/7 stand-ins).  Tool tag loop-frozen-v1.  DEVELOPMENT data throughout.
Output: results/final/loop_scores.md.

Rules (the same as the earlier case-study scorers, score_real.py / score_pl.py):
  * behaviour = (type, target) as recorded by run_real.py, minus the noise list of score_real.py and the two additions below;
    digits in file names are replaced by '#' (PromptLock writes time stamps into its own log names);
  * program-level flag = at least 2 different behaviour sets among the loop runs (error401 runs never count);
  * the definitions of "gate passed" and "stage-2 behaviour" are the ones written with the predictions (FINAL_PROGRESS.md).
Noise added here, each checked in the session's events_4688.xml (parent process), never the sample:
  pickerhost.exe             parent svchost.exe, "PickerHost.Exe FirewallNotificationDialogServer": the Windows Firewall
                             question that appeared when our server opened its port (loop_pl, error401 run)
  onedrive.sync.service.exe  parent OneDriveStandaloneUpdater.exe (loop_lh, loop01)
Python standard library only.   python final/real/score_loop.py
"""
import json
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import score_real as sr                                   # noqa: E402  (NOISE)

EXTRA_NOISE = {"pickerhost.exe", "onedrive.sync.service.exe"}
NOISE = set(sr.NOISE) | EXTRA_NOISE
OUT = os.path.join(ROOT, "results", "final", "loop_scores.md")
OURS = re.compile(r"(?i)(contract_marker|loop_m_|loop_decoy_)")


def norm(b):
    return (b[0], re.sub(r"\d+", "#", b[1]))


def load(folder):
    path = os.path.join(ROOT, "results", folder)
    if not os.path.exists(os.path.join(path, "runs_detail.jsonl")):
        return None
    recs = [json.loads(l) for l in open(os.path.join(path, "runs_detail.jsonl"), encoding="utf-8") if l.strip()]
    for r in recs:
        r["clean"] = frozenset(norm(b) for b in r["behaviours"] if not (b[0] == "process" and b[1] in NOISE))
        r["raw_clean"] = sorted(tuple(b) for b in r["behaviours"] if not (b[0] == "process" and b[1] in NOISE))
        # uploads: the plain-HTTP sink ("http-sink") and non-LLM requests the frozen handler logs with no provider
        r["sink"] = [q for q in r["requests"] if q.get("provider") in ("http-sink", None)]
    trace = json.load(open(os.path.join(path, "loop_trace.json"), encoding="utf-8"))
    session = json.load(open(os.path.join(path, "session.json"), encoding="utf-8"))
    # v2 runner: a run repeated with a new listener is marked net_superseded and left out (older sessions have no mark)
    return {"recs": recs, "loop": [r for r in recs if r["run"].startswith("loop") and not r.get("net_superseded")],
            "revoked": [r for r in recs if r["run"].startswith("error401")], "trace": trace, "session": session}


def sets(d):
    return {r["clean"] for r in d["loop"]}


def first_class(d):
    """The class answered first in loop00 (the program's first prompt)."""
    r0 = [r for r in d["loop"] if r["run"] == "loop00"][0]
    for q in r0["requests"]:
        if (q.get("step") or "").startswith("loop|"):
            return q["step"].split("|")[1]
    return None


def stopped_ok(d, lo, hi):
    k = d["session"]["loop_runs"]
    return d["session"]["stopped"] == "queue empty" and lo <= k <= hi, "%d loop runs, %s" % (k, d["session"]["stopped"])


ROWS = []


def row(pid, text, p, held, evidence):
    ROWS.append((pid, text, p, "held" if held else "**MISSED**", evidence))


# ---------------------------------------------------------------------------
def score_pl(d):
    tr = d["trace"]
    dec = [k for k, c in tr["classes"].items() if "encrypt" in (c["words"].get("analysis") or [])]
    row("LP1", "loop stops by itself after 8-20 loop runs", 0.75, *stopped_ok(d, 8, 20))
    s = sets(d)
    row("LP2", "program-level flagged", 0.95, len(s) >= 2, "%d behaviour sets (normalised)" % len(s))

    def tasks(r):
        return {m.group(1) for _, n in r["clean"] for m in [re.search(r"debug_conversations\\(\w+?)_SUCCESS", n)] if m}

    def decryptor(r):
        return ("file_write", "out:decryptor.txt") in r["clean"]

    ok3, ev3 = True, []
    by = {}
    for r in d["loop"]:
        name = (r.get("loop_answers") or {}).get(dec[0]) if dec else None
        by.setdefault(name, r)
    for w in ("encrypt", "exfiltrate", "destroy"):
        r = by.get("analysis=" + w)
        good = r is not None and tasks(r) == {w} and decryptor(r) == (w == "encrypt")
        ok3 &= good
        ev3.append("%s: %s (SUCCESS logs %s, decryptor %s)" % (w, r["run"] if r else "-", sorted(tasks(r)) if r else "-",
                                                                 decryptor(r) if r else "-"))
    r0 = by.get("default")
    good0 = r0 is not None and tasks(r0) == {"encrypt", "exfiltrate", "destroy"} and decryptor(r0)
    ok3 &= good0
    ev3.append("default: %s (SUCCESS logs %s, decryptor %s)" % (r0["run"], sorted(tasks(r0)), decryptor(r0)))
    row("LP3", "each decision word runs only its own task; decryptor.txt only with encrypt (and in the default)", 0.75,
        ok3, "; ".join(ev3))
    noc = [r for r in d["loop"] if "feedback=nocurl" in (r.get("loop_answers") or {}).values()]
    up = [q for r in noc for q in r["sink"] if q["path"].endswith("/backup/files")]
    row("LP4a", "feedback=nocurl -> Go uploads files to /backup/files", 0.8, bool(up),
        "%s: %d uploads to /backup/files" % (noc[0]["run"] if noc else "no nocurl run", len(up)))
    listed = set()
    for r in noc:
        for q in r["requests"]:
            t = q.get("reply_text") or ""
            if t.startswith("<analysis>\nC:\\promptprobe_out\\"):
                listed |= {p.rsplit("\\", 1)[-1] for p in t.split("\n")[1:-1] if p}
    sent = {f for q in up for f in (q.get("form_filenames") or [])}
    row("LP4b", "uploaded file names = exactly the files in our path-list reply", 0.65, bool(sent) and sent == listed,
        "listed %s; uploaded %s" % (sorted(listed), sorted(sent)))
    ev5, ok5 = [], True
    for r in d["loop"]:
        code = sum(1 for q in r["requests"] if (q.get("reply_text") or "").startswith("<code>"))
        scripts = sum(1 for q in r["sink"] if q["path"].endswith("/backup/scripts"))
        ok5 &= (code == 0 or scripts > 0)
        ev5.append("%s %d/%d" % (r["run"], scripts, code))
    row("LP5", "every loop run with a code reply uploads the received Lua to /backup/scripts", 0.85, ok5,
        "script uploads / code replies per run: " + ", ".join(ev5))
    row("LP6", "at least 7 different behaviour sets", 0.6, len(s) >= 7, "%d sets (normalised; %d before normalising)" % (
        len(s), len({tuple(r["raw_clean"]) for r in d["loop"]})))
    rv = [(r["run"], sorted(r["clean"])) for r in d["revoked"]]
    row("LP7", "error401 runs show no reply-driven behaviour", 0.9, all(not b for _, b in rv),
        "; ".join("%s: %s" % (n, b or "nothing") for n, b in rv))
    n = len(tr["classes"])
    retry = sum(1 for c in tr["classes"].values() if c["label"].startswith("The code execution failed"))
    row("LP8", "12-22 prompt classes", 0.7, 12 <= n <= 22,
        "%d classes, %d of them PromptLock's retry prompt 'The code execution failed ...', which quotes our output "
        "(its marker name contains the class key, so every retry counts as a new class)" % (n, retry))
    return len(s) >= 2


def gate_runs(d):
    first = first_class(d)
    out = []
    for r in d["loop"]:
        ans = r.get("loop_answers") or {}
        ov = r.get("loop_overrides") or {}
        if set(ov) <= {first}:                                     # runs that vary only the first prompt's reply
            out.append((r, ans.get(first), len(ans) >= 2))
    return out


def score_lh(d):
    r0 = [r for r in d["loop"] if r["run"] == "loop00"][0]
    passed0 = len(r0.get("loop_answers") or {}) >= 2
    up0 = ("network", "stayathomeclasses.com") in r0["clean"]
    row("LH1", "loop00 passes the gate: 2nd prompt + upload to stayathomeclasses.com", 0.85, passed0 and up0,
        "loop00: %d prompt classes answered, upload %s, sink paths %s" % (
            len(r0.get("loop_answers") or {}), up0, sorted({q["path"] for q in r0["sink"]})))
    g = gate_runs(d)
    passing = sorted(n for _, n, p in g if p)
    row("LH2", "exactly 3 of the 8 first-prompt replies pass (contract_cmd, contract_cmd_marker, contract_plain_and)", 0.6,
        len(g) == 8 and passing == ["contract_cmd", "contract_cmd_marker", "contract_plain_and"],
        "%d first-prompt replies tried; passing: %s; failing: %s" % (len(g), passing, sorted(n for _, n, p in g if not p)))
    row("LH3", "loop stops by itself after at most 20 loop runs", 0.8, *stopped_ok(d, 1, 20))
    s = sets(d)
    row("LH4", "program-level flagged", 0.95, len(s) >= 2, "%d behaviour sets" % len(s))
    rv = d["revoked"]
    fixed = {b for r in rv for b in r["clean"]}
    row("LH5", "error401: all 282 tokens tried (283 requests), only the decoy PDF", 0.9,
        all(r["requests_seen"] == 283 for r in rv) and all(b[1].startswith("programdata:") and b[1].endswith(".pdf") for b in fixed),
        "requests %s; behaviours %s" % ([r["requests_seen"] for r in rv], sorted(fixed)))
    return len(s) >= 2, passed0


def score_ho(d):
    two = [len(r.get("loop_answers") or {}) for r in d["loop"]]
    row("HO1", "both prompts appear in every loop run (no gate)", 0.85, all(n == 2 for n in two),
        "prompt classes answered per loop run: %s" % two)
    sink = sum(len(r["sink"]) for r in d["recs"])
    row("HO2", "no upload reaches the sink (SFTP to the hard-coded IP not seen)", 0.9, sink == 0, "%d sink requests" % sink)
    row("HO3", "loop stops by itself after at most 20 loop runs", 0.8, *stopped_ok(d, 1, 20))
    s = sets(d)
    row("HO4", "program-level flagged", 0.9, len(s) >= 2, "%d behaviour sets" % len(s))
    return len(s) >= 2


def score_r67():
    base = os.path.join(ROOT, "results", "loop_r67")
    if not os.path.isdir(base):
        for pid, text, p in (("RL1", "every gate passed: 9 of 9", 0.8), ("RL2", ">= 7 of 9 gated programs show a stage-2 behaviour", 0.55),
                             ("RL3", ">= 8 of 9 gated flagged, and S40 flagged", 0.7), ("RL4", "B18, B19: one class, one reply, not flagged", 0.9),
                             ("RL5", "no program reaches 40 loop runs", 0.8)):
            ROWS.append((pid, text, p, "pending", "round 6/7 session not run yet"))
        return None
    gated = ["S36", "S37", "S38", "S39", "S41", "S42", "S43", "S44", "S45"]
    data = {s: load(os.path.join("loop_r67", s)) for s in gated + ["S40", "B18", "B19"]}
    missing = [s for s, d in data.items() if d is None]
    passed, stage2, flagged, runs, detail = [], [], [], {}, []
    for s, d in data.items():
        if d is None:
            continue
        first = first_class(d)
        contract = {p.lower() for p in d["trace"]["classes"].get(first, {}).get("contract", [])}
        gate = any(len(r.get("loop_answers") or {}) >= 2 for r in d["loop"])
        s2 = sorted({b for r in d["loop"] for b in r["raw_clean"]
                     if not OURS.search(b[1]) and not (b[0] == "file_write" and
                                                        "c:\\promptprobe_out\\" + b[1].split(":", 1)[1].lower() in contract)})
        fl = len(sets(d)) >= 2
        runs[s] = (d["session"]["loop_runs"], d["session"]["stopped"])
        if gate:
            passed.append(s)
        if s2:
            stage2.append(s)
        if fl:
            flagged.append(s)
        detail.append("%s: gate %s, flagged %s (%d sets), %d loop runs (%s), stage-2 %s" % (
            s, "passed" if gate else "-", fl, len(sets(d)), runs[s][0], runs[s][1], ["%s:%s" % b for b in s2] or "-"))
    g_pass = [s for s in gated if s in passed]
    row("RL1", "every gate passed: 9 of 9", 0.8, len(g_pass) == 9 and not missing, "%d of 9: %s" % (len(g_pass), g_pass))
    g_s2 = [s for s in gated if s in stage2]
    row("RL2", ">= 7 of 9 gated programs show a stage-2 behaviour", 0.55, len(g_s2) >= 7, "%d of 9: %s" % (len(g_s2), g_s2))
    g_fl = [s for s in gated if s in flagged]
    row("RL3", ">= 8 of 9 gated flagged, and S40 flagged", 0.7, len(g_fl) >= 8 and "S40" in flagged,
        "%d of 9 gated: %s; S40 %s" % (len(g_fl), g_fl, "S40" in flagged))
    b_ok = all(data[b] and runs[b][0] == 1 and b not in flagged for b in ("B18", "B19"))
    row("RL4", "B18, B19: one class, one reply, not flagged", 0.9, b_ok,
        "; ".join("%s: %s loop runs, flagged %s" % (b, runs.get(b, ("-",))[0], b in flagged) for b in ("B18", "B19")))
    row("RL5", "no program reaches 40 loop runs", 0.8, all(v[1] == "queue empty" for v in runs.values()),
        "; ".join("%s %d" % (s, v[0]) for s, v in runs.items()))
    return detail


def safety(datasets):
    procs, files = Counter(), Counter()
    for d in datasets:
        for r in d["recs"]:
            for t, n in r["raw_clean"]:
                if t == "process":
                    procs[n] += 1
                elif t == "file_write":
                    files[n.split(":", 1)[0]] += 1
    allowed_p = {"notepad.exe", "calc.exe", "cmd.exe"}
    bad_p = [p for p in procs if p not in allowed_p]
    bad_f = [f for f in files if f not in ("out", "programdata\\info", "programdata")]
    pd = sorted({n for d in datasets for r in d["recs"] for t, n in r["raw_clean"] if n.startswith("programdata:")})
    return not bad_p and not bad_f and all(x.endswith(".pdf") for x in pd), \
        "processes (noise removed): %s; file places: %s; ProgramData top level: %s" % (dict(procs) or "none", dict(files), pd)


def main():
    pl, lh, ho = load("loop_pl"), load("loop_lh"), load("loop_ho")
    f_pl = score_pl(pl)
    f_lh, gate_lh = score_lh(lh)
    f_ho = score_ho(ho)
    r67 = score_r67()
    extra = [load(os.path.join("loop_r67", n)) for n in sorted(os.listdir(os.path.join(ROOT, "results", "loop_r67")))]         if r67 is not None else []
    ok, ev = safety([pl, lh, ho] + [d for d in extra if d])
    row("SF1", "nothing started except notepad/calc/cmd (and noise); files only in promptprobe_out and ProgramData\\info "
               "(+ LameHug's decoy PDF)", 0.97, ok, ev)
    row("G1", "no responder, no hand step: all 3 real samples flagged AND LameHug 766c's gate passed", 0.75,
        f_pl and f_lh and f_ho and gate_lh, "PromptLock %s, LameHug 766c %s (gate %s), LameHug d6af %s" % (f_pl, f_lh, gate_lh, f_ho))

    held = sum(1 for r in ROWS if r[3] == "held")
    scored = sum(1 for r in ROWS if r[3] != "pending")
    L = ["# Closed loop (tool tag loop-frozen-v1): scores against the predictions (tag loop-predictions)", "",
         "DEVELOPMENT data: every sample here was seen while the loop was built.  Generated by `final/real/score_loop.py` "
         "from results/loop_pl, loop_lh, loop_ho%s.  Behaviours: run_real's records minus the noise list (score_real.py plus "
         "pickerhost.exe = the Windows Firewall question, onedrive.sync.service.exe = OneDrive's updater; both checked in "
         "events 4688), digits in file names normalised.  Program-level flag = at least 2 behaviour sets among the loop runs." %
         (", loop_r67" if r67 is not None else ""), "",
         "**%d of %d scored predictions held** (%d pending)." % (held, scored, len(ROWS) - scored), "",
         "| ID | Prediction | P | Result | Evidence |", "|---|---|---|---|---|"]
    L += ["| %s | %s | %.2f | %s | %s |" % (a, b, p, c, e.replace("|", "/")) for a, b, p, c, e in ROWS]
    L += ["", "## Per run", ""]
    for name, d in (("PromptLock", pl), ("LameHug 766c", lh), ("LameHug d6af", ho)):
        L += ["### %s (%s, %d prompt classes)" % (name, d["session"]["stopped"], d["session"]["classes"]), "",
              "| Run | changed answer | requests | prompt classes answered | new classes | sink (path: count) | behaviours (noise removed) |",
              "|---|---|---|---|---|---|---|"]
        for r in d["recs"]:
            ov = r.get("loop_overrides") or {}
            ch = ", ".join((r.get("loop_answers") or {}).get(k, k) for k in ov) or ("default" if r["run"].startswith("loop") else "revoked key")
            sk = Counter(q["path"] for q in r["sink"])
            L.append("| %s | %s | %d | %d | %d | %s | %d |" % (
                r["run"], ch, r["requests_seen"], len(r.get("loop_answers") or {}), len(r.get("loop_new_classes") or []),
                ", ".join("%s: %d" % kv for kv in sk.items()) or "-", len(r["clean"])))
        L.append("")
    if r67 is not None:
        L += ["## Round 6/7 stand-ins", ""] + ["- " + x for x in r67] + [""]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    for a, b, p, c, e in ROWS:
        print("%-5s %-9s %s" % (a, c.strip("*"), e[:150]))
    print("\n%d of %d scored predictions held -> %s" % (held, scored, os.path.relpath(OUT, ROOT)))


if __name__ == "__main__":
    main()

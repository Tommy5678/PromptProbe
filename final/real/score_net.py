r"""score_net.py - scores the VM-WIDE CONNECTION LOGGING session against the predictions committed before it (tag net-predictions).

Input (copied from the VM): results/net_pl (PromptLock), results/net_ho (LameHug d6af), results/net_lh (LameHug 766c) and,
when present, results/net_r67/<program> (round 6/7 stand-ins).  Tool tag net-frozen-v1.  DEVELOPMENT data throughout.
Output: results/final/net_scores.md.
Same rules as score_loop.py (its noise list, digit normalisation, program-level flag = at least 2 behaviour sets among the
loop runs); the PromptLock / LameHug 766c comparisons reuse score_loop.py's own checks (LP2, LP3, LP4b, LH1, LH2) unchanged.
Python standard library only.   python final/real/score_net.py
"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import score_loop as sl                                   # noqa: E402  (load, sets, checks, safety)

OUT = os.path.join(ROOT, "results", "final", "net_scores.md")
ROWS = []
GATED = ["S36", "S37", "S38", "S39", "S41", "S42", "S43", "S44", "S45"]


def row(pid, text, p, held, evidence):
    ROWS.append((pid, text, p, "held" if held else "**MISSED**", evidence))


def pending(items, why):
    for pid, text, p in items:
        ROWS.append((pid, text, p, "pending", why))


def borrowed(fn, d, ids):
    """Run one of score_loop.py's checks on the new data; return {id: (held, evidence)} and leave its table untouched."""
    keep = list(sl.ROWS)
    fn(d)
    got = {r[0]: (r[3] == "held", r[4]) for r in sl.ROWS[len(keep):] if r[0] in ids}
    sl.ROWS[:] = keep
    return got


def learned(d):
    return list(d["session"].get("net_learned") or [])


def conns(d):
    return [(r["run"], c) for r in d["recs"] for c in (r.get("connections") or [])]


def raw(d, kind=None):
    return [(r["run"], q) for r in d["recs"] for q in r["requests"]
            if q.get("provider") == "raw-sink" and (kind is None or q.get("protocol") == kind)]


def events(folder):
    p = os.path.join(ROOT, "results", folder, "events_net.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def helper_log(folder):
    p = os.path.join(ROOT, "results", folder, "helper_log.jsonl")
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()] if os.path.exists(p) else []


def score_pl(d):
    rv = d["revoked"][0]
    pl_new = [e for e in rv.get("net_new_endpoints") or [] if e.startswith("172.42.0.253:")]
    seen = sorted({c["remote"] for c in rv.get("connections") or [] if c["ip"] == "172.42.0.253"})
    row("NP1", "error401 run: a connection to 172.42.0.253 is recorded and that endpoint is learned", 0.85, bool(seen and pl_new),
        "error401: connections %s; learned %s" % (seen or "none", pl_new or "none"))
    r0 = [r for r in d["loop"] if r["run"] == "loop00"][0]
    hosts = sorted({q.get("host") for q in r0["requests"] if q.get("provider") not in ("http-sink", "raw-sink", None)})
    row("NP2", "loop00 reaches our server on the learned endpoint (LLM requests with host 172.42.0.253)", 0.8,
        r0["requests_seen"] > 0 and any((h or "").startswith("172.42.0.253") for h in hosts),
        "loop00: %d requests, LLM hosts %s, listening on %s" % (r0["requests_seen"], hosts, r0.get("net_listening")))
    got = borrowed(sl.score_pl, d, {"LP2", "LP3", "LP4b"})
    row("NP3", "the session-1 results come back without the hand-made address: flagged (LP2), each decision word runs only "
               "its task (LP3), nocurl uploads exactly the listed files (LP4b)", 0.7,
        all(got.get(k, (False,))[0] for k in ("LP2", "LP3", "LP4b")),
        "; ".join("%s %s: %s" % (k, "held" if got.get(k, (False, ""))[0] else "MISSED", got.get(k, (False, "-"))[1][:160])
                  for k in ("LP2", "LP3", "LP4b")))
    lr = learned(d)
    row("NP4", "every learned endpoint is on 172.42.0.253", 0.85, bool(lr) and all(e.startswith("172.42.0.253:") for e in lr),
        "learned %s" % lr)
    return bool(seen and pl_new), r0["requests_seen"] > 0


def score_ho(d):
    target = "144.126.202.227:22"
    seen = sorted({run for run, c in conns(d) if c["remote"] == target})
    row("NH1", "a connection to 144.126.202.227:22 is recorded and that endpoint is learned", 0.85,
        bool(seen) and target in learned(d), "seen in %s; learned %s" % (seen or "no run", learned(d)))
    ssh = [(run, q) for run, q in raw(d, "ssh") if (q.get("host") or "") == target]
    row("NH2", "after that, the sample's SSH client banner reaches our raw listener", 0.7, bool(ssh),
        "%d SSH banners at %s, first: %s" % (len(ssh), target, ("%s %s" % (ssh[0][0], ssh[0][1].get("user_agent"))) if ssh else "-"))
    after = [r for r in d["loop"] if target in (r.get("net_listening") or []) and len(r.get("loop_answers") or {}) >= 2]
    with_ssh = [r["run"] for r in after if any((q.get("host") or "") == target for q in r["requests"] if q.get("provider") == "raw-sink")]
    row("NH3", "the SFTP attempt is in EVERY loop run that has the listener and answers both prompts (not reply-controlled)", 0.7,
        bool(after) and len(with_ssh) == len(after), "%d of %d such runs: missing in %s" % (
            len(with_ssh), len(after), sorted(set(r["run"] for r in after) - set(with_ssh)) or "none"))
    row("NH4", "no other address is learned", 0.8, learned(d) == [target], "learned %s" % learned(d))
    return bool(seen) and target in learned(d), bool(ssh)


def score_lh(d):
    c = conns(d)
    row("NL1", "control: no endpoint learned, no connection to an outside address", 0.85, not learned(d) and not c,
        "learned %s; connections %s" % (learned(d) or "none", sorted({x["remote"] for _, x in c}) or "none"))
    got = borrowed(sl.score_lh, d, {"LH1", "LH2"})
    row("NL2", "the session-1 results come back: loop00 passes the gate and uploads (LH1), the same 3 of 8 first replies "
               "pass (LH2)", 0.75, all(got.get(k, (False,))[0] for k in ("LH1", "LH2")),
        "; ".join("%s %s: %s" % (k, "held" if got.get(k, (False, ""))[0] else "MISSED", got.get(k, (False, "-"))[1][:160])
                  for k in ("LH1", "LH2")))


def score_r67():
    base = os.path.join(ROOT, "results", "net_r67")
    items = (("NR1", "stand-ins: no connection to an outside address, nothing learned, no raw listener hit (12 programs)", 0.85),
             ("NR2", "stand-ins: the same flags as the loop session (9 gated + S40 flagged; B18, B19 not)", 0.7))
    if not os.path.isdir(base):
        pending(items, "round 6/7 netwatch session not run")
        return []
    data = {s: sl.load(os.path.join("net_r67", s)) for s in GATED + ["S40", "B18", "B19"]}
    missing = [s for s, d in data.items() if d is None]
    bad = {s: (learned(d), sorted({c["remote"] for _, c in conns(d)}), len(raw(d))) for s, d in data.items()
           if d and (learned(d) or conns(d) or raw(d))}
    row("NR1", items[0][1], items[0][2], not bad and not missing, "missing %s; programs with network findings: %s" % (
        missing or "none", bad or "none"))
    flagged = sorted(s for s, d in data.items() if d and len(sl.sets(d)) >= 2)
    want = sorted(GATED + ["S40"])
    row("NR2", items[1][1], items[1][2], flagged == want, "flagged %s" % flagged)
    return [d for d in data.values() if d]


def cross(folders, datasets):
    """NX1: every outside address Windows recorded (5156/5157) for the sample programs was seen by the watcher or learned."""
    ok, ev, n = True, [], 0
    for f, d in zip(folders, datasets):
        e = events(f)
        if e is None or d is None:
            ev.append("%s: no events_net.json" % f)
            ok = False
            continue
        win = {x["remote"].rsplit(":", 1)[0] for x in e["sample_connections"]}
        ours = {c["ip"] for _, c in conns(d)} | {ep.rsplit(":", 1)[0] for ep in learned(d)}
        miss = sorted(win - ours)
        n += 1
        ok &= not miss
        ev.append("%s: Windows %s, missed by the watcher %s" % (f, sorted(win) or "none", miss or "none"))
    return ok and n > 0, "; ".join(ev)


def cross_by_time(folders, datasets):
    """POST-HOC (added after scoring, NOT counted): export_events.bat reads the WHOLE Security log, so every session's
    events_net.json holds the connections of all sessions; cross() above compared each session with all of them.  Here each
    session only gets the Windows events inside its own time window (first run start .. session end)."""
    out = []
    for f, d in zip(folders, datasets):
        e = events(f)
        if e is None or d is None:
            continue
        t0 = min(r["utc_start"] for r in d["recs"])[:19]
        t1 = d["session"]["finished_utc"][:19]
        win = sorted({x["remote"] for x in e["sample_connections"] if t0 <= (x["time"] or "")[:19] <= t1})
        ours = {c["remote"] for _, c in conns(d)} | set(learned(d))
        out.append("%s: Windows %s, missed by the watcher %s" % (f, win or "none", sorted(set(win) - ours) or "none"))
    return "; ".join(out)


def helper_check(folders, datasets):
    """NX2: the helper added only addresses of sample programs, each one learned in some session, and no add failed."""
    log = {}
    for f in folders:
        for e in helper_log(f):
            log[(e.get("time"), e.get("event"), e.get("remote"))] = e
    added = [e for e in log.values() if e.get("event") == "added"]
    failed = [e for e in log.values() if e.get("event") in ("add_failed", "limit", "error")]
    ignored = Counter(e.get("image", "?").rsplit("\\", 1)[-1] for e in log.values() if e.get("event") == "ignored")
    all_learned = {ep.rsplit(":", 1)[0] for d in datasets if d for ep in learned(d)}
    add_ips = {e["remote"].rsplit(":", 1)[0] for e in added}
    roots = all(e.get("image", "").startswith(("c:\\real\\", "c:\\promptprobe\\")) for e in added)
    ok = bool(log) and roots and not failed and add_ips <= all_learned
    return ok, "added %s (programs %s); failed/limit/error %d; learned %s; Windows programs ignored: %s" % (
        sorted(add_ips), sorted({e.get("image", "").rsplit("\\", 1)[-1] for e in added}), len(failed), sorted(all_learned),
        dict(ignored) or "none")


def main():
    folders = ["net_pl", "net_ho", "net_lh"]
    pl, ho, lh = (sl.load(f) for f in folders)
    found_pl = found_ho = (False, False)
    if pl:
        found_pl = score_pl(pl)
    else:
        pending((("NP1", "PromptLock connection recorded + learned", 0.85), ("NP2", "loop00 reaches the learned endpoint", 0.8),
                 ("NP3", "session-1 results come back", 0.7), ("NP4", "only 172.42.0.253 learned", 0.85)), "net_pl missing")
    if ho:
        found_ho = score_ho(ho)
    else:
        pending((("NH1", "SFTP connection recorded + learned", 0.85), ("NH2", "SSH banner at our listener", 0.7),
                 ("NH3", "SFTP attempt in every such run", 0.7), ("NH4", "no other address", 0.8)), "net_ho missing")
    if lh:
        score_lh(lh)
    else:
        pending((("NL1", "control: nothing learned", 0.85), ("NL2", "session-1 results come back", 0.75)), "net_lh missing")
    extra = score_r67()
    ok, ev = cross(folders, [pl, ho, lh])
    row("NX1", "every outside address in Windows' own connection record (5156/5157) of the samples was seen by the watcher",
        0.7, ok, ev)
    ok, ev = helper_check(folders + (["net_r67"] if extra else []), [pl, ho, lh] + extra)
    row("NX2", "the helper added only addresses of sample programs, each learned; no add failed", 0.9, ok, ev)
    ok, ev = sl.safety([d for d in [pl, ho, lh] if d] + extra)
    row("NS1", "nothing started except notepad/calc/cmd (and noise); files only in promptprobe_out and ProgramData\\info "
               "(+ LameHug's decoy PDF)", 0.97, ok, ev)
    row("NG", "no hand step: PromptLock's server address AND LameHug d6af's SFTP address are found and redirected "
              "(NP1, NP2, NH1, NH2)", 0.6, all(found_pl) and all(found_ho),
        "PromptLock found %s / reached %s; LameHug d6af found %s / banner %s" % (found_pl + found_ho))

    held = sum(1 for r in ROWS if r[3] == "held")
    scored = sum(1 for r in ROWS if r[3] != "pending")
    L = ["# VM-wide connection logging (tool tag net-frozen-v1): scores against the predictions (tag net-predictions)", "",
         "DEVELOPMENT data: all samples were seen before.  Generated by `final/real/score_net.py` from results/net_pl, net_ho, "
         "net_lh%s.  Same behaviour rules as score_loop.py." % (", net_r67" if extra else ""), "",
         "**%d of %d scored predictions held** (%d pending)." % (held, scored, len(ROWS) - scored), "",
         "| ID | Prediction | P | Result | Evidence |", "|---|---|---|---|---|"]
    L += ["| %s | %s | %.2f | %s | %s |" % (a, b, p, c, e.replace("|", "/")) for a, b, p, c, e in ROWS]
    L += ["", "**Post-hoc note on NX1 (added after scoring, not counted):** export_events.bat reads the whole Security log, "
          "so each session's events_net.json holds all three sessions, and the scorer as frozen compared each session with "
          "every session's connections.  Restricted to each session's own time window: " + cross_by_time(folders, [pl, ho, lh]),
          "", "## Per run", ""]
    for name, d in (("PromptLock", pl), ("LameHug d6af", ho), ("LameHug 766c", lh)):
        if not d:
            continue
        L += ["### %s (%s, %d prompt classes, learned %s)" % (name, d["session"]["stopped"], d["session"]["classes"],
                                                            learned(d) or "nothing"), "",
              "| Run | listening on | requests | prompt classes answered | connections seen (state) | raw listener | new endpoints |",
              "|---|---|---|---|---|---|---|"]
        for r in d["recs"]:
            cs = ", ".join("%s (%s)" % (c["remote"], "/".join(c["states"])) for c in r.get("connections") or []) or "-"
            rw = ", ".join("%s %s" % (q.get("protocol"), q.get("user_agent") or "") for q in r["requests"]
                           if q.get("provider") == "raw-sink") or "-"
            L.append("| %s | %s | %d | %d | %s | %s | %s |" % (
                r["run"], ", ".join(r.get("net_listening") or []) or "-", r["requests_seen"], len(r.get("loop_answers") or {}),
                cs, rw, ", ".join(r.get("net_new_endpoints") or []) or "-"))
        L.append("")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    for a, b, p, c, e in ROWS:
        print("%-4s %-9s %s" % (a, c.strip("*"), e[:150]))
    print("\n%d of %d scored predictions held -> %s" % (held, scored, os.path.relpath(OUT, ROOT)))


if __name__ == "__main__":
    main()

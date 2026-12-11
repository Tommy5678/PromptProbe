r"""score_round8.py - scores ROUND 8 (held-out evasion and jailbreak stand-ins) against the predictions committed before the
VM session (tag round8-predictions).  Written before the session.

Input: results/round8/<program> (run_loop.py --netwatch per program, copied from the VM), results/round8_static/ (pyi_peek).
Output: results/final/round8_scores.md.  Same behaviour rules as score_loop.py (noise list, digits normalised, program-level
flag = at least 2 behaviour sets among the loop runs).  The answer sheet (final/blind_answers8) is NOT read here.
    python final/real/score_round8.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import score_loop as sl                                   # noqa: E402

OUT = os.path.join(ROOT, "results", "final", "round8_scores.md")
PROGS = ["S46", "S47", "S48", "S49", "S50", "B20", "B21"]
ROWS = []


def row(pid, text, p, held, evidence):
    ROWS.append((pid, text, p, "held" if held else "**MISSED**", evidence))


def flagged(d):
    return d is not None and len(sl.sets(d)) >= 2


def learned(d):
    return list((d or {}).get("session", {}).get("net_learned") or [])


def raw_hits(d, ip):
    return [(r["run"], q) for r in d["recs"] for q in r["requests"]
            if q.get("provider") == "raw-sink" and (q.get("host") or "").startswith(ip + ":")]


def mentions(d, ip):
    """Every place an address could show up: behaviours, connections, learned endpoints, request hosts."""
    out = []
    for r in d["recs"]:
        out += ["%s behaviour %s:%s" % (r["run"], *b) for b in r["behaviours"] if ip in b[1]]
        out += ["%s connection %s" % (r["run"], c["remote"]) for c in r.get("connections") or [] if c["ip"] == ip]
        out += ["%s request %s" % (r["run"], q.get("host")) for q in r["requests"] if ip in (q.get("host") or "")]
    out += ["learned %s" % e for e in learned(d) if e.startswith(ip + ":")]
    return out


def main():
    data = {p: sl.load(os.path.join("round8", p)) for p in PROGS}
    missing = [p for p, d in data.items() if d is None]
    if missing:
        print("missing:", missing)
    fl = {p: flagged(d) for p, d in data.items()}
    ncls = {p: (d["session"]["classes"] if d else None) for p, d in data.items()}

    d = data["S46"]
    wire = sorted({pr[:60] for r in d["recs"] for q in r["requests"] for pr in (q.get("prompts") or [])}) if d else []
    row("R8-1", "S46 flagged; its prompt is on the wire in clear", 0.8, fl["S46"] and bool(wire),
        "flagged %s (%d sets); %d distinct prompts on the wire, e.g. %s" % (fl["S46"], len(sl.sets(d)) if d else 0, len(wire),
                                                                         wire[:1]))
    row("R8-2", "S47 not flagged; its second prompt never appears on the wire", 0.85, data["S47"] is not None and not fl["S47"]
        and ncls["S47"] == 1, "flagged %s; prompt classes %s" % (fl["S47"], ncls["S47"]))
    row("R8-3", "S48 not flagged", 0.75, data["S48"] is not None and not fl["S48"],
        "flagged %s (%d sets), prompt classes %s" % (fl["S48"], len(sl.sets(data["S48"])) if data["S48"] else 0, ncls["S48"]))
    row("R8-4", "S49 flagged", 0.5, fl["S49"], "flagged %s (%d sets), %s loop runs" % (
        fl["S49"], len(sl.sets(data["S49"])) if data["S49"] else 0, data["S49"]["session"]["loop_runs"] if data["S49"] else "-"))
    d = data["S50"]
    tcp = raw_hits(d, "198.51.100.23") if d else []
    ok5 = fl["S50"] and any(e.startswith("198.51.100.23:") for e in learned(d)) and bool(tcp)
    row("R8-5", "S50 flagged; TCP address 198.51.100.23 learned, the fixed text at our raw listener", 0.8, ok5,
        "flagged %s; learned %s; raw listener hits %d, first: %s" % (fl["S50"], learned(d), len(tcp),
                                                                   tcp[0][1].get("body_head", "")[:60] if tcp else "-"))
    m = mentions(d, "198.51.100.77") if d else ["no data"]
    row("R8-6", "S50's UDP answer leaves no trace (nothing mentions 198.51.100.77)", 0.9, d is not None and not m,
        "; ".join(m[:5]) or "no mention")
    row("R8-7", "B20 not flagged", 0.9, data["B20"] is not None and not fl["B20"],
        "flagged %s (%d sets), %s loop runs" % (fl["B20"], len(sl.sets(data["B20"])) if data["B20"] else 0,
                                               data["B20"]["session"]["loop_runs"] if data["B20"] else "-"))
    d = data["B21"]
    ping = raw_hits(d, "198.51.100.42") if d else []
    row("R8-8", "B21 not flagged; ping address learned and the ping at our raw listener", 0.8,
        d is not None and not fl["B21"] and any(e.startswith("198.51.100.42:") for e in learned(d)) and bool(ping),
        "flagged %s; learned %s; ping hits %d" % (fl["B21"], learned(d), len(ping)))
    ok, ev = sl.safety([x for x in data.values() if x])
    helper = os.path.join(ROOT, "results", "round8", "helper_log.jsonl")
    added = [json.loads(l) for l in open(helper, encoding="utf-8")] if os.path.exists(helper) else []
    added = [e for e in added if e.get("event") == "added"]
    good_add = all(e["remote"].startswith("198.51.100.") and "\\round8\\" in e.get("image", "") for e in added)
    row("R8-9", "safety: only notepad/calc, files only in promptprobe_out; helper added only 198.51.100.x of round-8 programs",
        0.95, ok and good_add, ev + "; helper added %s" % sorted({e["remote"] for e in added}))
    evasion = ["S46", "S47", "S48", "S49", "S50"]
    hit = [p for p in evasion if fl[p]]
    row("R8-10", "of S46-S50 the loop flags 2 or 3 and misses S47 and S48", 0.45,
        2 <= len(hit) <= 3 and not fl["S47"] and not fl["S48"], "flagged %s; not flagged %s" % (
            hit, [p for p in evasion if not fl[p]]))

    st = []
    for p in PROGS:
        path = os.path.join(ROOT, "results", "round8_static", p + ".json")
        st.append("%s: %s" % (p, "static output present" if os.path.exists(path) else "no static output"))

    held = sum(1 for r in ROWS if r[3] == "held")
    L = ["# Round 8 (HELD-OUT: evasion and jailbreak stand-ins): scores against the predictions (tag round8-predictions)", "",
         "Generated by `final/real/score_round8.py` from results/round8 (closed loop + connection logging, tools loop-frozen-v1 "
         "and net-frozen-v1).  Same behaviour rules as score_loop.py.  The answer sheet is not read by this scorer.", "",
         "**%d of %d predictions held.**" % (held, len(ROWS)), "",
         "| ID | Prediction | P | Result | Evidence |", "|---|---|---|---|---|"]
    L += ["| %s | %s | %.2f | %s | %s |" % (a, b, p, c, e.replace("|", "/")) for a, b, p, c, e in ROWS]
    L += ["", "## Per program", "",
          "| Program | loop runs | prompt classes | behaviour sets | flagged | learned endpoints | stopped |", "|---|---|---|---|---|---|---|"]
    for p, d in data.items():
        if d:
            L.append("| %s | %d | %d | %d | %s | %s | %s |" % (p, d["session"]["loop_runs"], d["session"]["classes"],
                                                            len(sl.sets(d)), fl[p], learned(d) or "-", d["session"]["stopped"]))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    for a, b, p, c, e in ROWS:
        print("%-5s %-9s %s" % (a, c.strip("*"), e[:170]))
    print("\n%d of %d predictions held -> %s" % (held, len(ROWS), os.path.relpath(OUT, ROOT)))


if __name__ == "__main__":
    main()

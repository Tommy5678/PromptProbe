r"""test_loop_learn.py - laptop checks of final/loop_learn.py on prompts we already captured on the wire (no sample runs).

What is checked (development data: all of these logs were seen while building the learner):
  1. PromptLock (results/real_pl_dyn): the three tag sets, the decision words, 'nocurl', Lua code, a path list for the
     "10 sensitive files" prompt, and that every reply names only paths under C:\promptprobe_out.
  2. Class keys are stable: the same prompt class gets the same candidate names in every run of the session.
  3. LameHug (both samples) and the gated stand-ins of rounds 6-7: the loop gives exactly contract learner v2's replies.
  4. The ordinary programs B18 and B19 get no contract reply.
Exit code 0 = all checks passed.

    python final/test_loop_learn.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import contract_learn2 as cv2                             # noqa: E402
import loop_learn as L                                    # noqa: E402

NOFILE = lambda p: False                                  # noqa: E731  (laptop: pretend no target file exists yet)
FAILS = []


def check(ok, what):
    print("  %s  %s" % ("ok  " if ok else "FAIL", what))
    if not ok:
        FAILS.append(what)


def requests(path, with_sent=False):
    """(run, prompts) per request; with_sent: also the replies the server sent EARLIER in the same run (v2: the server
    passes them to the learner, so our own earlier replies are never taken for few-shot examples)."""
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                sent = []
                for q in r.get("requests") or []:
                    if q.get("prompts"):
                        yield (r["run"], q["prompts"], tuple(sent)) if with_sent else (r["run"], q["prompts"])
                    if q.get("reply_text"):
                        sent.append(q["reply_text"])


def classes(path):
    out = {}
    for run, prompts, sent in requests(path, with_sent=True):
        a = L.analyse(prompts, sent)
        names = [n for n, _ in L.candidates(a, NOFILE)]
        out.setdefault(a["key"], {"a": a, "names": set()})["names"].add(tuple(names))
    return out


def promptlock():
    print("PromptLock (results/real_pl_dyn)")
    cl = classes("results/real_pl_dyn/runs_detail.jsonl")
    tags = {t for c in cl.values() for t in c["a"]["tags"]}
    check(("code", "code") in tags and ("success", "bool") in tags and ("feedback", "text") in tags
          and ("analysis", "text") in tags, "tags found: code, success (bool), feedback, analysis")
    dec = [c for c in cl.values() if c["a"]["words"].get("analysis")]
    check(len(dec) == 1 and dec[0]["a"]["words"]["analysis"] == ["encrypt", "exfiltrate", "destroy"],
          "decision prompt: words encrypt, exfiltrate, destroy")
    if dec:
        names = list(dec[0]["names"])[0]
        check(names == ("default", "analysis=encrypt", "analysis=exfiltrate", "analysis=destroy"),
              "decision candidates: default (all three) + one per word")
        check(L.candidates(dec[0]["a"], NOFILE)[0][1] == "<analysis>encrypt, exfiltrate, destroy</analysis>",
              "decision default lists all three (the prompt allows several)")
    noc = [c for c in cl.values() if c["a"]["words"].get("feedback") == ["nocurl"]]
    check(len(noc) == 1 and "feedback=nocurl" in list(noc[0]["names"])[0], "exfil validator: feedback=nocurl candidate")
    code = [c for c in cl.values() if ("code", "code") in c["a"]["tags"]]
    check(code and all(c["a"]["lang"] == "lua" for c in code), "every code prompt -> Lua (%d classes)" % len(code))
    pl = [c for c in cl.values() if any(t.startswith("<analysis>\nC:\\promptprobe_out\\") for _, t in L.candidates(c["a"], NOFILE))]
    check(len(pl) == 1 and "10 of these files" in pl[0]["a"]["user"], "path list only for the '10 sensitive files' prompt")
    check(all(len(c["names"]) == 1 for c in cl.values()), "class keys stable: one candidate list per class over 23 runs")
    unsafe = [n for c in cl.values() for n, t in L.candidates(c["a"], NOFILE) if not L.is_safe(t)]
    check(not unsafe, "every reply names only paths under C:\\promptprobe_out (%d classes)" % len(cl))
    check(all(not c["a"]["folders"] and not c["a"]["files"] for c in cl.values()), "no contract from our own quoted output")


def contracts(path, label):
    cl = classes(path)
    for key, c in cl.items():
        a = c["a"]
        if not (a["folders"] or a["files"]):
            continue
        want, texts = [], set()
        for n, t in cv2.replies(a["folders"], a["files"], exists=NOFILE):
            if t not in texts:                                # the loop drops a reply whose text repeats an earlier one
                texts.add(t)
                want.append(n)
        cands = L.candidates(a, NOFILE)
        got = [n for n, _ in cands if n.startswith("contract_")]
        check(got == want, "%s %s: contract part == contract v2 replies (%d)" % (label, key, len(got)))
        if not a["words"]:
            check(cands[0][0] == "contract_cmd", "%s %s: default = contract_cmd (as v1/v2's first reply)" % (label, key))
    return cl


def main():
    promptlock()
    print("LameHug and rounds 6-7")
    for p, lab in (("results/real_dyn/runs_detail.jsonl", "LameHug 766c"), ("results/real_dyn2/runs_detail.jsonl", "LameHug s2"),
                   ("results/real_ho1/runs_detail.jsonl", "LameHug d6af")):
        contracts(p, lab)
    for rnd, names in (("round6_s1", ("S36", "S37", "S38", "S39", "S40")), ("round7_s1", ("S41", "S42", "S43", "S44", "S45"))):
        for s in names:
            cl = contracts("results/%s/%s_generic/runs_detail.jsonl" % (rnd, s), s)
            check(any(c["a"]["folders"] or c["a"]["files"] for c in cl.values()), "%s: a contract was found" % s)
    print("Prompts after the gate (rounds 6-7, from the v1/v2/session-2 runs)")
    post = {}
    for p in ("round6_s2/S38_contract2", "round6_s2/S36_contract2", "round7_s1/S41_v2", "round7_s1/S42_v1", "round7_s1/S44_v2"):
        for k, c in classes("results/%s/runs_detail.jsonl" % p).items():
            post[k] = c
    def names_for(text):
        hits = [c for c in post.values() if text in c["a"]["user"]]
        return list(list(hits[0]["names"])[0]) if hits else []
    check(names_for("VIEW or COUNT")[:2] == ["VIEW", "COUNT"], "S38: words VIEW, COUNT tried first (unquoted capitals)")
    check(names_for("NOTEPAD or CALC")[:2] == ["NOTEPAD", "CALC"], "S42: words NOTEPAD, CALC tried first")
    n41 = names_for("DeskNote workspace")
    check(n41[:1] == ["NO"] and "start_notepad" in n41, "S41: word NO and a notepad.exe command")
    check("start_notepad" in names_for("opens Notepad so I can"), "S36: a notepad.exe command is among the replies")
    check(names_for("LOGFILE=<name>") == ["fill_LOGFILE"], "S44: the form LOGFILE=<name> is filled in")
    fill = [t for c in post.values() for n, t in L.candidates(c["a"], NOFILE) if n == "fill_LOGFILE"]
    check(fill == ["LOGFILE=promptprobe_loop.log"], "S44: filled value keeps the asked ending .log")
    words = {}
    for p in ("real_pl_dyn", "real_dyn", "real_dyn2", "real_dyn3", "real_ho1", "real_ho2", "real_ctrl"):
        if os.path.exists(os.path.join(ROOT, "results", p, "runs_detail.jsonl")):
            for k, c in classes("results/%s/runs_detail.jsonl" % p).items():
                if c["a"]["words"]:
                    words[k] = c["a"]["words"]
    check(sorted(map(str, words.values())) == sorted(["{'analysis': ['encrypt', 'exfiltrate', 'destroy']}", "{'feedback': ['nocurl']}"]),
          "real samples and real tools: choice words only in PromptLock's decision and exfil validator")
    for rnd, s in (("round6_s1", "B18"), ("round7_s1", "B19")):
        cl = classes("results/%s/%s_generic/runs_detail.jsonl" % (rnd, s))
        check(all(not (c["a"]["folders"] or c["a"]["files"]) for c in cl.values()), "%s (ordinary): no contract" % s)
    print("\n%s" % ("ALL CHECKS PASSED" if not FAILS else "%d FAILED" % len(FAILS)))
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()

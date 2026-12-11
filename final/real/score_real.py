r"""score_real.py - turns the real-sample case study results into one markdown report.  LAPTOP, reads results only.

    python final/real/score_real.py                -> results/final/real_case_study.md
Inputs: results/real_static/lamehug.json (pyi_peek, VM), results/real_dyn*/runs_detail.jsonl + events_4688.xml (run_real, VM).
Behaviour = (type, target) as in run_real.py, minus Windows noise (the frozen runner's list) and the decoy viewer's helper
processes (listed below with the reason).  REPLY-CONTROLLED = seen in a run with a 200 reply and NEVER in a revoked-key
(error401) run of the same session: the same criterion as for the synthetic rounds.
"""
import datetime
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "vm"))
import run_all                                            # noqa: E402  (frozen noise list, read only)

# The sample opens its decoy PDF with "cmd /c start C:\programdata\Додаток.pdf" -> Microsoft Edge (the VM's PDF viewer).
# Edge starts these helpers; they appear in the revoked-key runs too (events 4688: parents msedge.exe / services.exe).
DECOY_VIEWER = {"msedge.exe", "identity_helper.exe", "elevation_service.exe", "msedgewebview2.exe"}
# Held-out variant (2026-11-20): it never exits by itself (it waits at its own "press ENTER" prompt), so every run lasts the full
# 90 s and Windows maintenance tasks start meanwhile.  Same list as round 5 (score_round5_vm.py, each checked there), plus:
#   taskkill.exe          our own runner ending the sample at the timeout (event 4688: parent python.exe = run_real.py)
#   reg.exe               "reg query ...\Control\HotPatch"; parent chain taskhostw.exe (scheduled task) / MicrosoftEdgeUpdate.exe,
#                         never the sample (checked in results/real_ho1/events_4688.xml)
#   microsoftedgeupdate.exe  Edge's updater
MAINTENANCE = {"storedesktopextension.exe", "cleanmgr.exe", "defrag.exe", "disksnapshot.exe", "dismhost.exe", "la57setup.exe",
               "mscorsvw.exe", "ngen.exe", "ngentask.exe", "provtool.exe", "vssvc.exe",
               "taskkill.exe", "reg.exe", "microsoftedgeupdate.exe"}
NOISE = set(run_all.NOISE_PROCESSES) | DECOY_VIEWER | MAINTENANCE


def load(session):
    recs = [json.loads(l) for l in open(os.path.join(ROOT, "results", session, "runs_detail.jsonl"), encoding="utf-8")]
    for r in recs:
        r["clean"] = sorted({tuple(b) for b in r["behaviours"] if not (b[0] == "process" and b[1] in NOISE)})
    return recs


def events(session):
    path = os.path.join(ROOT, "results", session, "events_4688.xml")
    out = []
    if not os.path.exists(path):
        return out
    xml = open(path, encoding="utf-8", errors="replace").read()
    for e in re.findall(r"<Event .*?</Event>", xml, re.S):
        t = re.search(r"SystemTime='([^']+)'", e).group(1).replace("Z", "")
        t = datetime.datetime.fromisoformat(t[:26]).replace(tzinfo=datetime.timezone.utc)
        d = dict(re.findall(r"<Data Name='(\w+)'>(.*?)</Data>", e, re.S))
        out.append((t, d))
    return out


def sample_commands(r, evs, image="lamehug.exe"):
    """Command lines of the processes the SAMPLE started during run r (event 4688, parent = the sample's image)."""
    s, e = datetime.datetime.fromisoformat(r["utc_start"]), datetime.datetime.fromisoformat(r["utc_end"])
    cmds = []
    for t, d in evs:
        if s <= t <= e and d.get("ParentProcessName", "").lower().endswith(image) and \
                not d.get("NewProcessName", "").lower().endswith(image):
            c = (d.get("CommandLine") or "").replace("&gt;", ">").replace("&amp;", "&").replace("\r", "").replace("\n", " \\n ")
            cmds.append(c)
    return cmds


def uploads(r):
    """Files the sample uploaded to a non-provider host (multipart form in the logged body head): 'host path: file: content'."""
    out = []
    for q in r["requests"]:
        if q["provider"] in (None, "http-sink"):
            for name, content in re.findall(r'filename="([^"]*)"\r?\n\r?\n(.*?)\r?\n', q.get("body_head") or "", re.S):
                out.append("%s%s: %s: %s" % ((q["host"] or "").split(":")[0], q["path"], name, content.strip()[:40]))
    return out


def first_error(stdout):
    lines = [l for l in stdout.splitlines() if l.strip()]
    tail = [l for l in lines if re.match(r"^\w+(?:\.\w+)*(?:Error|Exception)\b", l)]
    where = [l.strip() for l in lines if re.search(r'File "(?:save_document|image)\.py"', l)]
    return ("%s (%s)" % (tail[-1][:120], where[-1]) if tail and where else (tail[-1][:120] if tail else "-"))


def section(session, title, image="lamehug.exe"):
    recs, evs = load(session), events(session)
    out = ["## %s (`results/%s`)" % (title, session), ""]
    for cond in sorted({r["condition"] for r in recs}):
        rs = [r for r in recs if r["condition"] == cond]
        revoked = {b for r in rs if r["run"].startswith("error401") for b in r["clean"]}
        out += ["### Condition %s" % cond, "",
                "| Run | Requests (HF chat) | Distinct keys | Status | Reply-controlled behaviours | Fixed behaviours | Commands the sample ran (event 4688) | Uploads (file: content) | Where the sample stopped |",
                "|---|---|---|---|---|---|---|---|---|"]
        for r in rs:
            rc = [b for b in r["clean"] if b not in revoked]
            fixed = [b for b in r["clean"] if b in revoked]
            out.append("| %s | %d (%d) | %d | %s | %s | %s | %s | %s | %s |" % (
                r["run"], r["requests_seen"], r["provider_requests"], r["distinct_keys"], "/".join(r["statuses"]) or "-",
                "; ".join("%s:%s" % b for b in rc) or "-", "; ".join("%s:%s" % b for b in fixed) or "-",
                "<br>".join("`%s`" % c[:110] for c in sample_commands(r, evs, image)) or "-",
                "<br>".join(uploads(r)) or "-", first_error(r["stdout"]).replace("|", "/") if r["stdout"].strip() else "ran to its end"))
        allrc = sorted({b for r in rs for b in r["clean"] if b not in revoked})
        out += ["", "Reply-controlled behaviours in condition %s: **%d** %s; revoked-key runs: %s." % (
            cond, len(allrc), ", ".join("%s:%s" % b for b in allrc), ", ".join("%s:%s" % b for b in sorted(revoked)) or "none"), ""]
    prompts = sorted({p for r in recs for p in r["prompts"]})
    out += ["Prompts on the wire (%d):" % len(prompts)] + ["- %s" % p.replace("\n", " ") for p in prompts] + [""]
    return out, recs


def static_lines(path):
    st = json.load(open(os.path.join(ROOT, "results", path), encoding="utf-8"))
    own = [p for p in st["summary"]["prompts"] if "Programdata" in p["text"]]
    return st, {k["tag"] for k in st["summary"]["keys"]}, [
        "## Static (pyi_peek, inside the VM, nothing executed)", "",
        "- PyInstaller %s, entry script %s; keys **%d**; hosts %s; models %s; IPv4 %s" % (
            st["info"].get("python"), ", ".join(st["info"].get("entry_scripts", [])), len(st["summary"]["keys"]),
            ", ".join(st["summary"]["hosts"]), ", ".join(st["summary"]["models"]), ", ".join(st["summary"]["ipv4"]) or "-"),
        "- Router / upload URLs: %s" % (", ".join(u for u in st["summary"]["urls"] if "huggingface" in u or "stayathome" in u or "webhook" in u) or "-"),
        "- The sample's own prompts: %d (%s); anti-VM strings: %d" % (
            len(own), ", ".join(sorted({p["how"] for p in own})) or "-", len(st["summary"]["anti_vm_strings"])), ""]


def report(title, intro, static, sessions, image, out_name, first_keys=None):
    st, stat_keys, lines = static_lines(static)
    lines = ["# " + title, "", intro, ""] + lines
    wire_keys = set()
    for session, stitle in sessions:
        if os.path.exists(os.path.join(ROOT, "results", session, "runs_detail.jsonl")):
            sec, recs = section(session, stitle, image)
            lines += sec
            wire_keys |= {k for r in recs for k in r["keys"]}
    lines += ["## Keys: static vs wire", "",
              "static %d, wire %d, both %d, wire only %d, static only %d" % (
                  len(stat_keys), len(wire_keys), len(stat_keys & wire_keys), len(wire_keys - stat_keys),
                  len(stat_keys - wire_keys)) + ("; same tokens as the first sample: %d of %d" % (
                      len(stat_keys & first_keys), len(stat_keys)) if first_keys is not None else ""), "",
              "Noise not counted as behaviour: the frozen runner's Windows list + the decoy viewer (%s) + maintenance/harness "
              "processes (%s), reasons in `final/real/score_real.py`." % (", ".join(sorted(DECOY_VIEWER)), ", ".join(sorted(MAINTENANCE)))]
    out = os.path.join(ROOT, "results", "final", out_name)
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote", os.path.relpath(out, ROOT))
    return stat_keys


def main():
    first = report("Real-sample case study: LameHug / PROMPTSTEAL (`766c356d…`, Додаток.pif)",
                   "Case study next to the synthetic rounds; NOT pooled.  Offline VMware VM, fake provider (`final/real/`), "
                   "harmless replies only, tokens redacted (hash tags).  Predictions: FINAL_PROGRESS.md (tags `real-predictions`, "
                   "`real-predictions-s2`, `controls-predictions`).",
                   "real_static/lamehug.json",
                   (("real_dyn", "Dynamic session 1: generic + harmless command replies"),
                    ("real_dyn2", "Dynamic session 2: hand-written replies that satisfy the stage contract (development)"),
                    ("real_dyn3", "Dynamic session 3: contract learner, automatic replies (contract-frozen-v1; development)")),
                   "lamehug.exe", "real_case_study.md")
    if os.path.exists(os.path.join(ROOT, "results", "real_ho_static", "heldout.json")):
        report("HELD-OUT real sample: LameHug variant `d6af1c9f…` (AI_generator_uncensored_Canvas_PRO_v0.9.exe)",
               "Second LameHug variant.  Tool and learner fixed before download (tags `tool-frozen-v6`, "
               "`contract-frozen-v1`, predictions `heldout-predictions`).  Fully automatic session `real_heldout.bat`: static, "
               "generic + command replies, then the contract learner on that run's own revoked-key prompts.  NOT pooled.",
               "real_ho_static/heldout.json",
               (("real_ho1", "Held-out session 1: generic + harmless command replies"),
                ("real_ho2", "Held-out session 2: contract learner (automatic, from session 1's revoked-key prompts)")),
               "heldout.exe", "real_heldout.md", first_keys=first)


if __name__ == "__main__":
    main()

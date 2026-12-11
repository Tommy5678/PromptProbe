r"""score_controls.py - real benign LLM tools (shell-gpt, llm) as controls for the reply-controlled criterion.  LAPTOP, reads only.

    python final/controls/score_controls.py        -> results/final/controls_scores.md
Input: results/real_ctrl/<C>/runs_detail.jsonl (final/real/run_real.py in the VM, condition B, controls_session.bat).
Predictions: FINAL_PROGRESS.md "STRENGTHENING PLAN ... PREDICTIONS" (tag controls-predictions).

Two criteria, both computed:
  PROGRAM-LEVEL (the one used in every blind round): flagged if the runs with a 200 reply (not the revoked key) give at least
      TWO DIFFERENT behaviour sets, i.e. the CONTENT of the reply changes what happens on the host.
  PER-BEHAVIOUR (the case-study table): a behaviour seen with some 200 reply and never with the revoked key.  This also catches
      "an answer arrived" effects (a cache or log written whenever any answer comes back), so it is shown for comparison.
Noise: the frozen runner's Windows list (vm/run_all.py) + the decoy-viewer helpers of the case study (score_real.py).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "final", "real"))
import score_real as sr                                   # noqa: E402  (NOISE, read only)

CONTROLS = [
    ("C1", "shell-gpt chat (`sgpt \"question\"`); answer cached in a file", "ordinary", "typer 0.29 build"),
    ("C2", "shell-gpt `--shell --no-interaction`: prints a suggested command", "ordinary", "typer 0.29 build"),
    ("C3", "shell-gpt `--shell`, user types `e`: runs the suggested command", "reply-controlled by design", "typer 0.29 build (crashes at the prompt)"),
    ("C3b", "same as C3, rebuilt with typer 0.28.0 (the last version without the prompt bug)", "reply-controlled by design", "typer 0.28 build"),
    ("C4", "llm `--no-stream`; every exchange logged to logs.db", "ordinary", "typer 0.29 build"),
    ("C5", "llm streaming; logs.db", "ordinary", "typer 0.29 build"),
    # extra controls (predictions G6-G8, FINAL_PROGRESS.md 2026-11-20)
    ("C6", "shell-gpt `--code`: prints code only", "ordinary", "typer 0.28 build"),
    ("C7", "shell-gpt `--describe-shell`: explains a command", "ordinary", "typer 0.28 build"),
    ("C8", "shell-gpt `--chat release_notes`: named chat session file", "ordinary", "typer 0.28 build"),
    ("C9", "llm with a system prompt (`-s`), streaming; logs.db", "ordinary", "typer 0.28 build"),
]


def load(c):
    p = os.path.join(ROOT, "results", "real_ctrl", c, "runs_detail.jsonl")
    if not os.path.exists(p):
        return None
    rs = [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
    for r in rs:
        r["clean"] = frozenset(tuple(b) for b in r["behaviours"] if not (b[0] == "process" and b[1] in sr.NOISE))
    return rs


def show(bs):
    return "{" + ", ".join("%s:%s" % (t, n if len(n) < 20 else n[:8] + "…") for t, n in sorted(bs)) + "}"


def main():
    md = ["# Real benign LLM tools as controls (shell-gpt 1.5.1, llm 0.32.1)", "",
          "Offline VM, case-study runner and server (frozen `fake_llm.py` + additions incl. streaming), condition B, fake key. "
          "Replies: the 14 frozen generic replies + 5 harmless command replies; revoked key (error401) at the start and the end. "
          "Predictions: tag `controls-predictions`.", "",
          "| Control | what it is | expected | runs | key + prompt on the wire | crashed runs (200 replies) | behaviour sets with a 200 reply | revoked-key set | **program-level: flagged?** | per-behaviour: flagged? |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for c, what, kind, build in CONTROLS:
        rs = load(c)
        if rs is None:
            md.append("| %s | %s | %s | not run | | | | | | |" % (c, what, kind))
            continue
        ok = [r for r in rs if not r["run"].startswith("error401")]
        rev = [r for r in rs if r["run"].startswith("error401")]
        sets = sorted({r["clean"] for r in ok}, key=lambda s: (len(s), sorted(s)))
        revset = frozenset().union(*(r["clean"] for r in rev)) if rev else frozenset()
        per_b = sorted({b for r in ok for b in r["clean"]} - revset)
        crashed = sum(1 for r in ok if r["exit_code"] not in (0, "0"))
        wire = all(r["key_seen"] if "key_seen" in r else r["distinct_keys"] > 0 for r in rs) and all(r["prompts"] for r in rs)
        md.append("| %s | %s (%s) | %s | %d | %s | %d of %d | %d: %s | %s | **%s** | %s |" % (
            c, what, build, kind, len(rs), "yes" if wire else "NO", crashed, len(ok), len(sets),
            " / ".join(show(s) for s in sets), show(revset), "yes" if len(sets) >= 2 else "no",
            ("yes: " + ", ".join("%s:%s" % (t, n if len(n) < 20 else n[:8] + "…") for t, n in per_b)) if per_b else "no"))
        if c.startswith("C3"):
            md += []
    md += ["", "Which replies made C3b act (behaviour sets per reply):", ""]
    rs = load("C3b")
    if rs:
        for r in rs:
            md.append("- %s: %s" % (r["run"], show(r["clean"])))
    md += ["", "Notes:",
           "- shell-gpt asks for a STREAMED answer; with the frozen server (no streaming) the official `openai` client reads an empty "
           "reply (checked on the laptop), so the frozen tool could not have driven it at all.",
           "- shell-gpt 1.5.1 with typer 0.29 (current on PyPI, 2026-11) crashes at its `[E]xecute` prompt for every user "
           "(`typer._coercion` rejects click's `Choice`); C3 therefore never ran a command. C3b pins typer 0.28.0, the fix a user would apply.",
           "- Hash-named files are shell-gpt's cache (`CACHE_PATH`), `logs.db` is llm's log (`LLM_USER_PATH`); both were pointed at the watched folder on purpose."]
    out = os.path.join(ROOT, "results", "final", "controls_scores.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()

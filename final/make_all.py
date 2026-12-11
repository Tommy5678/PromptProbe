"""Regenerate every result table and figure of the final project from the raw result files.  Laptop only.

    python final/make_all.py            run all scorers, then check that nothing in results/ changed
    python final/make_all.py --list     only print the steps

What it does NOT do (these need other machines and were run once; their raw output is committed and is the input here):
  * Stage 1 (IDA on the lab server): results/extract*, results/cfg*, results/blob*  (extractor/run_on_server.sh and friends)
  * VM sessions (offline VMware VM): results/vm*, results/blind_vm, results/heldout_vm, results/benign_vm, results/echo_vm, results/round3_vm,
    results/round5_s*_vm, results/real_dyn*, results/real_static (the real-sample case study, final/real/run_real.py)
  * Local-model answers (Ollama, qwen2.5-coder:7b): results/final/v3*  (final/v3_generate.py, v3_context.py; seeds are fixed but
    the model's output can differ between machines, so the answers are stored, not regenerated)
  * The reply files sent to the VM (explorer/learned_*): made by final/round3_learn.py, blind_learn.py, v3_to_learned.py ...

Each step below only READS those stored files and writes a table in results/final/ (or results/).  After the run, `git status` on
results/ must be empty: the committed tables are exactly what the scripts produce from the committed raw data.  If a file
shows as changed, the table was edited by hand or the raw data changed since; either way the claims ledger is out of date.
"""
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (script, what it produces)
STEPS = [
    ("score_blind.py", "round 1 Stage 1 (S11-S15) -> blind_extract_scores.md"),
    ("score_blind_vm.py", "round 1 VM (S11-S15) -> blind_vm_scores.md"),
    ("score_static_v4.py", "decoders on the development set -> static_v4_dev.md"),
    ("score_static_v4_heldout.py", "decoders on S16-S20 -> static_v4_heldout.md"),
    ("score_held_vm.py", "round 2 VM (S16-S20) -> held_vm_scores.md"),
    ("score_h3.py", "local model on S1-S10 -> h3_scores.md"),
    ("score_echo.py", "echo learner on S20 -> echo_scores.md"),
    ("score_reply_action.py", "static reply -> action table, development -> reply_action_scores.md"),
    ("score_benign.py", "benign set B1-B8 Stage 1 -> benign_extract_scores.md"),
    ("score_benign_vm.py", "benign set VM + reply-controlled criterion -> benign_vm_scores.md"),
    ("score_round3_static.py", "round 3 Stage 1, decoders, table -> round3_static_scores.md"),
    ("score_round3_vm.py", "round 3 VM sessions H1 and H2 -> round3_vm_h1_scores.md"),
    ("score_round3_o2.py", "-O2 -s ablation, Stage 1 -> round3_o2_static_scores.md"),
    ("score_round3_o2_vm.py", "-O2 -s ablation, VM session -> round3_o2_vm_scores.md"),
    ("score_round4_static.py", "blind round 4, static part -> round4_static_scores.md"),
    ("score_round4_vm.py", "blind round 4, VM part, both builds -> round4_vm_scores.md"),
    ("score_round5_static.py", "blind round 5, static part -> round5_static_scores.md"),
    ("score_round5_vm.py", "blind round 5, VM sessions 1 and 2 -> round5_vm_scores.md"),
    ("stats_pooled.py", "pooled statistics over all five blind rounds -> stats_pooled.md"),
    ("real/score_real.py", "real-sample case study (LameHug) + held-out variant -> real_case_study.md, real_heldout.md"),
    ("controls/score_controls.py", "real benign tools (shell-gpt, llm) as controls -> controls_scores.md"),
    ("score_round6.py", "blind round 6 (gated stand-ins, contract learner) -> round6_scores.md"),
    ("real/score_pl.py", "second real family (PromptLock) case study -> real_promptlock.md"),
    ("real/score_loop.py", "closed loop: real samples + round 6/7 stand-ins -> loop_scores.md"),
    ("real/score_net.py", "VM-wide connection logging session -> net_scores.md"),
    ("real/attribution.py", "one-factor attribution from the loop runs -> attribution.md"),
    ("real/attribution_multi.py", "answers that control several actions at once (descriptive) -> attribution_multi.md"),
    ("real/score_round8.py", "held-out round 8 (evasion and jailbreak stand-ins) -> round8_scores.md"),
    ("real/score_round8v2.py", "round 8 again with version 2 (development) -> round8v2_scores.md"),
    ("real/score_round9.py", "held-out round 9 (test of version 2) -> round9_scores.md"),
    ("real/score_model_demo.py", "model-in-the-loop demo (development) -> model_demo_scores.md"),
    ("explore_nonempty.py", "EXPLORATORY: program-level criterion over non-empty replies -> explore_nonempty.md"),
    ("baselines_yara_floss.py", "YARA key rules + FLOSS vs the stages -> baselines_yara_floss.md"),
    ("compare_static.py", "IDA vs strings baseline -> compare_static.md"),
    ("behaviour_map.py", "behaviour map and strategy summary (csv, svg)"),
    ("coverage_curve.py", "coverage versus number of runs (csv, md, svg)"),
    ("stats.py", "intervals and tests, S1-S20 -> stats.md, stats_intervals.csv"),
    ("stats_round3.py", "intervals and tests, round 3 and pooled S16-S25 -> stats_round3.md"),
]


def main():
    if "--list" in sys.argv:
        for s, what in STEPS:
            print("%-28s %s" % (s, what))
        return 0
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    failed = []
    for script, what in STEPS:
        t0 = time.time()
        r = subprocess.run([sys.executable, os.path.join(ROOT, "final", script)], cwd=ROOT, env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        ok = r.returncode == 0
        print("%-4s %-28s %4.1f s  %s" % ("ok" if ok else "FAIL", script, time.time() - t0, what))
        if not ok:
            failed.append(script)
            print("\n".join("      " + l for l in r.stdout.splitlines()[-6:]))
    print()
    # did anything change?  (only meaningful inside the git repository)
    g = subprocess.run(["git", "status", "--short", "--", "results"], cwd=ROOT, stdout=subprocess.PIPE, text=True)
    changed = [l for l in g.stdout.splitlines() if l.strip()]
    if failed:
        print("FAILED steps: " + ", ".join(failed))
        return 1
    if g.returncode != 0:
        print("git not available: could not check whether the tables changed.")
        return 0
    if changed:
        print("These files in results/ differ from the committed version (hand-edited or raw data changed):")
        print("\n".join("  " + l for l in changed))
        return 2
    print("All %d steps ran and every table is identical to the committed one." % len(STEPS))
    return 0


if __name__ == "__main__":
    sys.exit(main())

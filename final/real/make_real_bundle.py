r"""make_real_bundle.py - packs the real-sample case-study tools into ONE zip for the VM.  Runs on the LAPTOP.

    python final/real/make_real_bundle.py          -> dist/promptprobe_real.zip   (dist/ is git-ignored: contains a private key)
Extract into C:\promptprobe in the VM; everything lands in C:\promptprobe\real\.
Contains TOOLS ONLY: the frozen fake server and runner (read only), the frozen regexes, the case-study scripts, our test CA
certificate and the extra server certificate.  NEVER the sample: the real sample goes into the VM separately, still in its
password-protected zip, and is extracted only there.
"""
import hashlib
import os
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FILES = ["server/fake_llm.py", "server/ca.crt", "vm/run_all.py", "extractor/patterns.py",
         "final/real/redact.py", "final/real/pyi_peek.py", "final/real/real_server.py", "final/real/run_real.py",
         "final/real/certs/real_server.crt", "final/real/certs/real_server.key",
         "final/real/setup_real_vm.bat", "final/real/real_static.bat", "final/real/real_session.bat",
         "final/real/export_events.bat", "final/real/real_session2.bat", "final/real/session2_replies.json",
         "final/controls/controls_session.bat", "final/real/real_session3.bat", "final/real/contract_replies_dev.json",
         "final/contract_learn.py", "final/real/real_heldout.bat", "final/controls/controls_c3b.bat",
         "final/controls/controls_extra.bat", "final/round6_session.bat",
         # round 6 session 2: learner v2, the reply files (text) and the session-1 run records the learner reads
         "final/contract_learn2.py", "final/round6_session2.bat",
         # PromptLock (second real family): Go static reader
         "final/real/go_peek.py", "final/real/pl_static.bat",
         "final/real/pl_responder.py", "final/real/setup_pl_vm.bat", "final/real/pl_session.bat",
         "final/round7_session.bat",
         # closed loop (2026-12-07): learner, driver (the server addition 6 is in real_server.py)
         "final/loop_learn.py", "final/real/run_loop.py", "final/real/loop_session.bat", "final/loop_round67.bat",
         # VM-wide connection logging (2026-12-08): watcher, admin helper, setup + check, event export, sessions
         "final/real/netwatch.py", "final/real/net_helper.py", "final/real/setup_net_vm.bat", "final/real/net_check.py",
         "final/real/export_net_events.py", "final/real/net_session.bat", "final/net_round67.bat",
         "final/net_round8.bat", "final/net_round8v2.bat", "final/real/export_round_events.bat",
         "final/net_round9.bat",
         # model-in-the-loop demo (2026-12-09): runner, session script, the model's answers (written on the laptop)
         "final/real/run_model_demo.py", "final/model_demo.bat", "final/model_demo/replies.json",
         # automated pipeline (2026-12-10): one-time admin setup (scheduled tasks) and the export task
         "final/real/setup_pipeline_vm.bat", "final/real/export_task.bat"] + \
        ["final/round6_s2/%s_%s.json" % (s, k) for s in ("S36", "S37", "S38", "S39", "S40", "B18") for k in ("oracle", "v3")] + \
        ["results/round6_s1/%s_generic/runs_detail.jsonl" % s for s in ("S36", "S37", "S38", "S39", "S40", "B18")]
# The one program allowed in this bundle: the BENIGN control build (shell-gpt + llm from PyPI, final/controls/controls_main.py).
CONTROLS = "samples/controls/bin/controls.exe"
# Round 6 harmless stand-ins (safety-read by a reviewer agent, 2026-11-20): also allowed.
ROUND6 = ["samples/round6/bin/%s.exe" % s for s in ("S36", "S37", "S38", "S39", "S40", "B18")] + \
         ["samples/round7/bin/%s.exe" % s for s in ("S41", "S42", "S43", "S44", "S45", "B19")] + \
         ["samples/round8/bin/%s.exe" % s for s in ("S46", "S47", "S48", "S49", "S50", "B20", "B21")] + \
         ["samples/round9/bin/%s.exe" % s for s in ("S51", "S52", "S53", "B22")]   # rounds 8, 9: after the safety read


def main():
    files = FILES + [f for f in [CONTROLS] + ROUND6 if os.path.exists(os.path.join(ROOT, f))]
    allowed = set([CONTROLS] + ROUND6)
    missing = [f for f in files if not os.path.exists(os.path.join(ROOT, f))]
    if missing:
        raise SystemExit("missing (run final/real/make_real_cert.py first?): " + ", ".join(missing))
    if any(f not in allowed and ("samples" in f or f.endswith((".exe", ".pif", ".zip"))) for f in files) or \
            any("samples/real" in f for f in files):
        raise SystemExit("refusing: the bundle must not contain any sample")
    out = os.path.join(ROOT, "dist", "promptprobe_real.zip")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(os.path.join(ROOT, f), "real/" + f)
    with open(out, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    print("wrote dist/promptprobe_real.zip (%d files, sha256 %s...)" % (len(files), digest[:16]))


if __name__ == "__main__":
    main()

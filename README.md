# PromptProbe

**Analysing malware that takes its orders from an LLM, by playing the model.**

Shivani Karthikeyan and Aarushi Bansal. CS 6747 Advanced Malware Analysis, Georgia Tech, Fall 2026.

Some recent malware (LameHug / PROMPTSTEAL, PromptLock) does not get its commands from the attacker's server.
It sends a prompt to a large language model and runs the reply. A normal sandbox handles this badly: the
embedded API key is usually revoked, so the program does nothing, and one run only shows one reply.
PromptProbe takes the place of the model. It reads keys and prompts from the binary, redirects the program's
LLM traffic to a fake provider inside an offline VM, and answers with many learned replies to find out what each
reply makes the program do.

The full write-up is the report, [`PromptProbe_Final_Report.pdf`](PromptProbe_Final_Report.pdf); this repository holds everything
needed to replicate it.

---

## Contents

| Path | What it is |
| --- | --- |
| `PromptProbe_Final_Report.pdf` | The final report (13 pages, IEEE two-column) |
| `results/final/claims_ledger.md` | **Every number in the report**, with its result file, the commit of its prediction and its label (held-out, development, exploratory, case study) |
| `results/final/` | All score tables (generated) |
| `results/` (other folders) | Raw data of every run: fake-server logs, runner output, IDA output, Windows event exports |
| `extractor/` | Stage 1, static: IDA scripts (headless IDAPython, built on our Lab 4 data-dependence plugin `lab4_plugin.py`, see step 2 below), decoders, control-flow dump |
| `server/` | Stage 2: fake LLM provider (`fake_llm.py`), test-CA generator, VM setup script |
| `vm/` | VM runner (`run_all.py`) and the step-by-step VM guide (`VM_SETUP.md`) |
| `explorer/` | Stage 3 word learners and the replies they produced for each round |
| `final/` | Everything after the midpoint: blind-round briefs and answer sheets, session scripts, learners (`contract_learn2.py`, `wire_learn.py`, `loop_learn.py`, local-model scripts `v3_*.py`), scorers, statistics, `make_all.py` |
| `final/real/` | Real-sample harness: PyInstaller and Go string readers, server additions, closed-loop driver (`run_loop.py`), connection logging (`netwatch.py`, `net_helper.py`), VM session scripts |
| `final/controls/` | Real AI tools (shell-gpt, llm) used as controls |
| `samples/` | Synthetic test programs: sources, build scripts, ground truth. The exact compiled programs are in `samples/samples_bin.zip.001` to `.010` (one split, password-protected archive) |
| `eval/` | Scoring helpers |

---

## Safety

- **No real malware is included.** The three real samples are listed below by hash and source only.
- **All synthetic programs are harmless by design.** They can only start `notepad.exe` or `calc.exe` or write
  under `C:\promptprobe_out\`. Some imitate LLM-controlled malware, so antivirus products may flag the compiled
  files; that is why they are in a password-protected archive (password `infected`). Extract it with 7-Zip:
  `7z x samples/samples_bin.zip.001 -pinfected` from the top folder of the project (the files go back to their original folders under `samples/`).
- **All API keys in the synthetic programs are fake**, shaped like real ones on purpose (`sk-proj-…`, `AIza…`,
  `hf_…`, `sk-ant-…`). LameHug carries real stolen Hugging Face tokens; they are stored only as hashes.
- **Run samples only inside a VM with its network adapter disconnected**, and revert it to a clean snapshot
  afterwards. The VM runner refuses to start unless it is inside VMware, the provider names resolve to
  127.0.0.1 and there is no internet connection.
- The private keys of the test certificate authority are not included; `python server/make_certs.py` creates new ones.

### Real samples (not included)

| Family | SHA-256 | Source |
| --- | --- | --- |
| LameHug / PROMPTSTEAL | `766c356d6a4b00078a0293460c5967764fcd788da8c1cd1df708695f3a15b777` | ANY.RUN public task |
| LameHug (held-out variant) | `d6af1c9f5ce407e53ec73c8e7187ed804fb4f80cf8dbd6722fc69e15e135db2e` | ANY.RUN public task |
| PromptLock | `e24fe0dd0bf8d3943d9c4282f172746af6b0787539b371e6626bdb86605ccd70` | MalwareBazaar |

---

## Quick check: rebuild every result table (any machine, about a minute)

The raw data of every run is included, so all score tables can be recomputed without IDA, a VM or a model.

Requirements: Python 3.9 or newer, `scipy` and `yara-python` (we used Python 3.13, scipy 1.15, yara-python 4.5),
and 7-Zip. One step scans the compiled programs with YARA and a string search, so extract them first (they are only
read, never run):

```
7z x samples/samples_bin.zip.001 -pinfected
pip install scipy yara-python
python final/make_all.py           # 38 scoring steps; each table is compared with the included version
python final/make_all.py --list    # only list the steps
```

Expected result: every step prints `ok`, and no table in `results/` differs from the included version.
`make_all.py` does not rerun what needs other machines (IDA, the VM sessions, the local model); their raw output
in `results/` is its input.

---

## Rerunning the experiments

Everything below was run by hand once per round; the scripts record exactly what was run.

**1. Build the synthetic programs (Windows).** C programs need 32-bit MinGW GCC (MSYS2 `mingw-w64-i686-gcc`),
because the IDA data flow tracks arguments pushed on the stack: `samples\build.bat`. Rounds 5 to 9 also contain
Python programs packaged with PyInstaller (one file per program) and a C# and a PowerShell program. Rounds 3 to 5
have their own `build.bat`; the Python programs of rounds 6 to 9 were packaged with `pyinstaller --onefile <program>.py`
in a separate virtual environment, and each round's `BIN_SHA256.txt` lists the hashes of the builds we ran. The exact
builds are in the `samples/samples_bin.zip.*` archive, so rebuilding is optional.

**2. Stage 1, static analysis (IDA Pro with IDAPython, headless).** The scripts are Python 3.9 compatible.
`extractor/run_on_server.sh` and `extractor/run_cfg_on_server.sh` show the exact `idat` command lines
(`idat -c -A -L<log> -S"promptprobe_extract.py <out_dir>" sample.exe`); set the IDA path and folders for your
machine. These IDA scripts import `lab4_plugin.py`, our data-dependence plugin from a graded course lab; it is included
in the course submission archive but not in the public repository. Everything else, including `make_all.py`, runs
without it. The decoder pass needs no IDA: `python extractor/blob_decode.py samples/bin/S1.exe --out results/blob`.
The PyInstaller and Go readers are `final/real/pyi_peek.py` and `final/real/go_peek.py`.

**3. Stage 2, the analysis VM.** Follow `vm/VM_SETUP.md`: a Windows 10/11 VM in VMware Workstation with
Python installed, then `python server/make_certs.py` on the host (needs the `cryptography` package), `vm/make_vm_bundle.py` to package the
files, and `server\setup_vm.bat` (as administrator) inside the VM to install the test CA and the hosts redirect.
Disconnect the network adapter and take a snapshot before any sample is copied in.

**4. Stage 3, sessions.** Each round has a session script in `final/` (for example `round7_session.bat`,
`net_round9.bat`); its header says which tool tag, which replies and which results folder it uses. The runner
itself is `python vm/run_all.py` (see `--help`). Local-model replies come from Ollama with
`qwen2.5-coder:7b` (`python final/v3_generate.py --model qwen2.5-coder:7b`).

**5. Real samples and the closed loop.** Inside the VM: `final\real\setup_real_vm.bat`, `setup_pl_vm.bat` and
`setup_net_vm.bat` (administrator, once), then `final\real\loop_session.bat` (closed loop on the three real
samples) and `net_session.bat` (connection logging; `net_helper.py` runs in a second, administrator window).
Each script header lists its exact arguments.

**6. Score.** Copy each session's results folder back into `results/` and run `python final/make_all.py`.

---

## Where to find each part

Programs are in `samples/`, the brief each helper was given in `final/blind_brief*/`, the answer sheets in
`final/blind_answers*/`, raw data in `results/` and score tables in `results/final/`. `python final/make_all.py --list`
shows which scorer writes which table.

| Part | Programs | Brief / answer sheet | Raw data in `results/` | Score tables in `results/final/` |
| --- | --- | --- | --- | --- |
| Development set S1-S10, ordinary B1-B8 | `src/`, `benign/`, `ground_truth.json` | written by us | `extract`, `extract_benign`, `cfg`, `cfg_benign`, `blob_dev`, `reply_action`, `reply_action_benign`, `vm*`, `results_v3_dev`, `benign_vm` | `results/summary.md`, `results/extract_scores.md`, `reply_action_scores`, `benign_*_scores`, `h3_scores`, `static_v4_dev`, `stats` |
| Round 1, S11-S15 | `blind/` | `blind_brief/`, `blind_answers/` | `extract_blind`, `blind_vm` | `blind_extract_scores`, `blind_vm_scores` |
| Round 2, S16-S20 | `blind2/` | `blind_brief2/`, `blind_answers2/` | `extract_heldout`, `blob_heldout`, `heldout_vm` (first, failed session: `heldout_vm_h1_failed_spaced_json`), `echo_vm` | `static_v4_heldout`, `held_vm_scores`, `echo_scores` |
| Round 3, S21-S25, B9-B12 (+ `-O2 -s` ablation) | `round3/` | `blind_brief3/`, `blind_answers3/` | `extract_round3`, `cfg_round3`, `blob_round3`, `reply_action_round3` (each also `..._o2`), `round3_vm`, `round3_o2_vm` | `round3_static_scores`, `round3_vm_h1_scores`, `round3_o2_*_scores`, `stats_round3` |
| Round 4, S26-S30, B13-B15 | `round4/` | `blind_brief4/`, `blind_answers4/` | `extract_`, `cfg_`, `blob_`, `reply_action_round4_o0` and `..._o2`, `round4_o0_vm`, `round4_o2_vm` | `round4_static_scores`, `round4_vm_scores` |
| Round 5, S31-S35, B16-B17 | `round5/` | `blind_brief5/`, `blind_answers5/` | `extract_`, `cfg_`, `blob_`, `reply_action_`, `wire_extract_round5`, `static_round5`, `round5_s1_vm`, `round5_s2_vm` | `round5_static_scores`, `round5_vm_scores` |
| Round 6, S36-S40, B18 | `round6/` | `blind_brief6/`, `blind_answers6/` | `round6_s1`, `round6_s2` | `round6_scores` |
| Round 7, S41-S45, B19 | `round7/` | `blind_brief7/`, `blind_answers7/` | `round7_s1` | `round7_scores` (rebuilt by `python final/score_round7.py`) |
| Round 8, S46-S50, B20-B21 | `round8/` | `blind_brief8/`, `blind_answers8/` | `round8_static`, `round8`, `round8v2` | `round8_scores`, `round8v2_scores` |
| Round 9, S51-S53, B22 | `round9/` | `blind_brief9/`, `blind_answers9/` | `round9_static`, `round9` | `round9_scores` |
| Real samples (case studies) | not included (hashes above) | - | LameHug `real_static`, `real_dyn`, `real_dyn2`, `real_dyn3`; held-out LameHug `real_ho_static`, `real_ho1`, `real_ho2`; PromptLock `real_pl_static`, `real_pl_dyn` | `real_case_study`, `real_v3_scores`, `real_heldout`, `real_promptlock` |
| Real AI tools (controls) | `final/controls/` | - | `real_ctrl` | `controls_scores` |
| Closed loop, connection logging, attribution | rounds 6-7 + real samples | - | `loop_pl`, `loop_lh`, `loop_ho`, `loop_r67`, `net_pl`, `net_lh`, `net_ho`, `net_r67` | `loop_scores`, `net_scores`, `attribution`, `attribution_multi` |
| Local model in the loop | rounds 8-9 | - | `model_demo` | `model_demo_scores` |
| Jailbreak / injection test | S49 | - | `jailbreak` | `jailbreak_scores` (rebuilt by `python final/jailbreak_test.py`; reuses the saved answers but needs Ollama with the two models) |
| Static baselines, statistics | all rounds | - | `baseline`, `baseline_floss` | `baselines_yara_floss`, `compare_static`, `stats_pooled` |
| Wire adapter (development check) | rounds 2-4 | - | `wire_extract_round2dev`, `..._round3dev`, `..._round4dev` | `wire_dev_check` |

Every number in the report is listed with its table in `results/final/claims_ledger.md`.

---

## How the evaluation was kept honest

- The tool was frozen with a git tag in our development repository before each test (`tool-frozen-midpoint` … `tool-frozen-v6`,
  `contract-frozen-v1/v2`, `loop-frozen-v1/v2`, `net-frozen-v1/v2`).
- Predictions, most with a probability, were committed before every run and never edited; misses are reported
  in the report and the ledger.
- Blind programs were written by separate AI coding sessions that saw only a short brief (`final/blind_brief*/`);
  their answer sheets (`final/blind_answers*/`) stayed sealed until scoring.
- Every reported number is labelled in `results/final/claims_ledger.md`.

This submission is a single clean snapshot. The ledger cites commit hashes and tags from our development
repository, which holds the dated history of every freeze and prediction. Code comments and score tables also
refer to `FINAL_PROGRESS.md`, our development log where the predictions were written before each run. Both are
available on request.

---

## Results at a glance

From `results/final/claims_ledger.md`; held-out unless marked.

| Result | Number |
| --- | --- |
| Sent keys captured by the fake provider, rounds 1-5 | 45 of 45 |
| Sent keys found statically by IDA, debug builds / optimised builds | 26 of 44 / 2 of 8 |
| Reachable behaviours seen with a revoked key, rounds 1-5 | 0 of 61 |
| Reachable behaviours found by the local model + word learners | 39 of 41 |
| Unseen stage gates passed by the second contract learner | 5 of 5 |
| Blind ordinary programs falsely flagged as reply-controlled | 1 of 13 |
| Evasion programs flagged: round 8 (version 1) / round 9 (version 2) | 2 of 5 / 0 of 3 |
| Closed loop: real samples flagged without a sample-specific responder (development) | 3 of 3 |

The real samples are case studies and are not pooled with these numbers. Main limits: static analysis is no
better than simple baselines on plain keys and breaks on optimised builds; the criterion detects a mechanism,
not intent; against an author who knows the tool, the reply learner is the weak point.

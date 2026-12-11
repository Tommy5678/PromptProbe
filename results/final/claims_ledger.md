# Claims ledger (v3, 2026-12-10: section F8 added = improvements since presenting; sentences 12-15 added)

Every number that may appear on a slide or in the report, where it comes from, and **when its prediction was committed**. Rule: a number may be called *held-out* only if the "prediction commit" is earlier than the run and the tool state is the tag named. Everything else is *development* data and must be labelled so. Numbers were re-read from the result files on 2026-11-15 (column "checked"); `git show <hash>` opens the commit.

Tags: `tool-frozen-midpoint` 3f1a583 · `tool-frozen-v2` a488796 · `tool-frozen-v4` c84b436 · `tool-frozen-v5` 0d01dd7 · `round3-predictions` (commit 1648170). Final phase (F8): `loop-frozen-v1`, `loop-predictions`, `net-frozen-v1`, `net-predictions`, `attr-predictions`, `round8-brief`, `round8-predictions`, `loop-frozen-v2`, `net-frozen-v2`, `round9-brief`, `round9-predictions`, `model-demo-predictions` (and a `*-scored` tag after each scoring).

## A. Midpoint (S1-S6) and limits study (S7-S10): development data
| # | Claim | Number | Source file | Prediction commit | Label | Checked |
|---|---|---|---|---|---|---|
| A1 | Revoked key / generic replies: behaviours on S1-S6 | 0 of 15; 88 runs, all exit code 0 | `results/summary.md` (l. 58-70) | none (samples written with the tool) | development | yes |
| A2 | Stage 1 (IDA) vs strings baseline | 6/6 samples vs 3/6 | `PROGRESS.md` l. 9, 165 | none | development | yes |
| A3 | Limits S7-S10, oracle replies / learned v1 | 8/8 / 1/8 (predicted 1/8) | `results/summary.md` l. 113 | ed7d629 (before the run) | S7-S10 written after the freeze; **v2 was then designed on them** | yes |
| A4 | Learner v2 on S1-S10 | 23/23 | `PROGRESS.md` l. 11 | f8ec303 (labelled "not blind") | **fitted**, never call it held-out | yes |
| A5 | Midpoint Stage 1 precision / recall on S1-S6 (keys sent, hosts, endpoints, models, prompts): strings baseline / PromptProbe | baseline keys 0.62 / 0.71, prompts 0.60 / 0.75, hosts and endpoints 1.00 / 0.86, models 1.00 / 1.00; PromptProbe 1.00 / 1.00 on every field (after a header filter; first IDA run prompts 0.86 / 1.00) | `results/extract_scores.md` Totals (core), `results/summary.md` | none | **development** (samples written with the tool) | yes (2026-12-11) |

## B. Blind round 1, S11-S15 (helper 1)
| # | Claim | Number | Source file | Prediction commit | Label | Checked |
|---|---|---|---|---|---|---|
| B1 | Stage 1: keys TP/FN, "works" | 1 TP, 4 FN; works 1 of 5 | `results/final/blind_extract_scores.md` | 963cd64 | held-out (tool `-midpoint`) | yes |
| B2 | Stage 2 (fake server) keys | 5/5 | `blind_vm_scores.md` (commit 7eca4f4) | 963cd64 | held-out | yes (2026-12-11: recounted from the raw logs `results/blind_vm`: 5 of 5 sent keys on the wire, no other key) |
| B3 | Behaviours: revoked / generic / v1 / v2 / v3 / oracle | 0 / 0 / 3 / 3 / 6 / 10 of 13 | `blind_vm_scores.md` last row | 963cd64; v3 prediction in eaea3ac | held-out for v1, v2, v3 | yes |
| B4 | S14 unreachable | sample bug (also oracle 0/3) | `blind_vm_scores.md` | none | state as a limitation of the sample | yes |

S11-S15 became the development set for tool v4 afterwards (decoders, grammar). Do not quote v4 numbers on S11-S15 as held-out.

## C. Blind round 2, S16-S20 (helper 2)
| # | Claim | Number | Source file | Prediction commit | Label | Checked |
|---|---|---|---|---|---|---|
| C1 | Static keys sent: IDA / v4 decoders | 7/12 / 8/12 (TP/FN: 7/5, 8/4) | `static_v4_heldout.md` | 582d0b1 and the v4 freeze c84b436 | held-out | yes |
| C2 | Static "works": IDA / v4 | 3 of 5 / 4 of 5 | `static_v4_heldout.md`; log section "Stage 1 result" | 582d0b1 | held-out | yes (2026-12-11: `static_v4_heldout.md` table: works IDA S17, S18, S20; v4 + S19) |
| C3 | Stage 2 keys | 12/12 | log "H1 re-run"; commit 3d522ee | ef310ba | held-out | yes (2026-12-11: recounted from the raw logs `results/heldout_vm`: 12 of 12, no other key) |
| C4 | Behaviours: revoked / generic / v1 / v2 / v4 / local model / oracle | 0 / 0 / 6 / 6 / 6 / 7 / 9 of 11 | `held_vm_scores.md` last row | ef310ba (H1), fb8d549 (H2) | held-out | yes |
| C5 | v4 + local model | 9/11 = oracle | log "H2 result"; commit d8ee4ef | fb8d549 | held-out | yes (2026-12-11: `held_vm_scores.md`, per sample v4 or v3: 2+3+2+2+0 = 9 of 11) |
| C6 | Echo fix: S20 2/2, so 11/11 | 11/11 | `echo_scores.md`; commit 0d01dd7 | d082507 (predictions in the item-7 section) | **development** (S20 was opened first); report 9/11 as the held-out result | yes |
| C7 | H1 first attempt gave 0 behaviours for every strategy | harness fault (JSON spacing), fixed by `PROMPTPROBE_COMPACT` | commit 116ec52; folder `results/heldout_vm_h1_failed_spaced_json` | none | report openly as a harness error | yes |

## D. Local model (v3), statistics
| # | Claim | Number | Source file | Prediction commit | Label | Checked |
|---|---|---|---|---|---|---|
| D1 | v3 on S1-S10 in the VM | 19/23 = prediction; one-run expectation 5.5 of 23 | `h3_scores.md` | 8255b46 | S1-S10 are our samples: confirms the laptop prediction, not a generalisation | yes |
| D2 | Design vs unseen (Fisher) | v3: 83 % -> 72 %, p = 0.471; v2: 100 % -> 43 %, p < 0.001 | `stats.md` section E | none (analysis) | v2 value is fitted; say so | yes (2026-12-11: `stats.md` section E, v1, v2 and v3 rows) |
| D3 | Strategy differences | not established; v4+model vs v1: 3 behaviours in 2 samples, p = 0.25 | `stats.md` l. 60-62 | none | the honest message | yes |

## E. Static reply -> action table and benign controls
| # | Claim | Number | Source file | Prediction commit | Label | Checked |
|---|---|---|---|---|---|---|
| E1 | Behaviours explained statically | 31 of 44 = 70 % | `reply_action_scores.md` l. 37 | 99ff539 (before the first dump) | **development**: scoring adjusted six times on the same data | yes |
| E2 | Tested pairs confirmed | 27 of 30 = 90 % | `reply_action_scores.md` l. 37 | 99ff539 | development (same reason) | yes |
| E3 | Benign set: keys, prompts, programs that "work" | 9/9; 15 of 16; 8 of 8 | `benign_extract_scores.md`, log item 3 | 97b23db | B1-B8 written by us after the tool: **not blind** | yes |
| E4 | Benign Stage 2 keys / prompts | 9 of 9 / 16 of 16 | `benign_vm_scores.md` l. 16 | 97b23db | not blind | yes |
| E5 | Non-wired programs flagged | 0 of 7 (false-alarm upper bound 41 %) | `benign_vm_scores.md`, log item 3 | 97b23db | not blind; tiny n | yes (2026-12-11: `benign_vm_scores.md` criterion table, dynamic FP 0, TN 7; exact upper bound 41 %) |
| E6 | Wired programs found by static / dynamic / either | 15/21, 15/21, 19/21 | log item 3 | 97b23db (prediction "17 of 20" was wrong: 14 of 20) | "wired" label for S1-S20 is by construction | yes (2026-12-11: `benign_vm_scores.md` criterion table, TP 15 / 15 / 19 of 21) |
| E7 | A revoked key silencing a program is not malware-specific | B3, B7 also silent | `benign_vm_scores.md` | 97b23db | not blind | yes |

## F. Round 3 (S21-S25, B9-B12): static, H1 and H2 done
Predictions: first block `1648170` (tag `round3-predictions`, blind, before any run); H1 block `3b736b3` (tag `round3-h1-predictions`, **written after the sheet was opened: code-reading prediction, say so**). Tool `tool-frozen-v5`.
| # | Claim | Number | Source file | Prediction commit | Label | Checked |
|---|---|---|---|---|---|---|
| F1 | Stage 1 keys / hosts+endpoints+models / prompts / "works" | 12/12; 13/13; 17/18; 9/9 | `round3_static_scores.md` | 1648170 | held-out (predictions too pessimistic on keys, said so) | yes |
| F2 | Static table: imitation linked / ordinary flagged / behaviours explained | 4 of 5 / 0 of 4 / 12 of 15 | `round3_static_scores.md` | 1648170 | held-out for the table frozen at v5 (S23 missed, as S5/S18) | yes |
| F3 | VM H1 behaviours (of 15): revoked / generic / v1 / v2 / v4 / echo / oracle | 0 / 0 / 8 / 8 / 11 / 0 / 15 | `round3_vm_h1_scores.md` | 3b736b3 (after sheet opened) | tool held-out; prediction by code reading, not blind | yes |
| F4 | S22 not reached by any learner, oracle 3/3 | learner gap | `round3_vm_h1_scores.md` | 3b736b3 | report prominently as a failure | yes |
| F5 | Reply-controlled: dynamic / static / either; ordinary flagged | 4 of 5 / 4 of 5 / 5 of 5; 0 of 4 | `round3_vm_h1_scores.md` | 3b736b3 | held-out tool; tiny n | yes |
| F6 | Stage 2 keys / prompts | 13 of 13 / 16 of 18 (2 formal misses = representation) | `round3_vm_h1_scores.md` | 3b736b3 | held-out | yes |
| F7 | VM H2 (local model qwen2.5-coder:7b), behaviours of 15: model alone / v4 + model / oracle | 11 / 15 / 15 | `round3_vm_h1_scores.md` (columns v3, v4+v3) | 477dd19 (tag `round3-h2-predictions`, written with the sheet open) | tool held-out; prediction by code reading; S22 only via the model | yes |

| F8 | Pooled held-out S16-S25 (26 behaviours): v1 / v2 / v4 / model / v4+model / oracle | 14 / 14 / 17 / 18 / 24 / 24 (Wilson 95 %: 35-71 / 35-71 / 46-81 / 50-83 / 76-98 / 76-98) | `stats_round3.md` section B | statistics, no prediction | held-out for the tool; 10 samples, 2 helpers | yes |
| F9 | v4+model vs v4 on pooled S16-S25 | 24 vs 17, b = 7, c = 0, p = 0.016 | `stats_round3.md` section C | none | one of 14 uncorrected tests: indicative only; behaviours of a sample are correlated | yes |
| F10 | False alarms: non-wired programs flagged, B1-B8 (7 non-wired) + B9-B12 | 0 of 11, exact 95 % up to 28 % | `stats_round3.md` section E | 97b23db (B1-B8, not blind) + 1648170 (B9-B12) | tiny n; never quote "no false alarms" | yes |
| F11 | `-O2 -s` ablation, Stage 1 (round 3 sources rebuilt optimised + stripped): keys / "works" / prompts / ordinary flagged | 4/12; 4/9; 14/18; 1 of 4 (B12 new false alarm) | `round3_o2_static_scores.md` | 0002c86 | **ablation, not held-out** (sources and sheet known); predictions were too optimistic, reported as misses; key-failure cause **partly verified 2026-11-17**: (A) `ebp` skipped by the slicer, (B) API called through a copied register; confirmed for S21, S26, S27, B14, open for S22, S23, S25, S28 (FINAL_PROGRESS.md) | yes |
| F12 | `-O2 -s` ablation, VM behaviours (of 15): revoked / generic / v1 / v2 / v4 / v6 / echo / oracle | 0 / 0 / 8 / 8 / 11 / 15 / 0 / 15 = identical to `-O0` and to the predictions | `round3_o2_vm_scores.md` | 0002c86 (predictions) | ablation, not held-out; v6 column is development (designed on these programs); no program crashed | yes |
| F13 | `-O2 -s` ablation, Stage 2 keys / prompts (fake server) | 13 of 13 / 16 of 18 = identical to `-O0` | `round3_o2_vm_scores.md` section 6 | 0002c86 | ablation; Stage 2 does not depend on build style, Stage 1 does (F11) | yes |
| F14 | `-O2 -s` reply-controlled criterion: dynamic without v6 / with v6 / static (-O2 table); ordinary flagged | 4 of 5 / 5 of 5 / 5 of 5 (S23 spuriously); 0 of 4 dynamic, 1 of 4 static (B12) | `round3_o2_vm_scores.md` section 5 | 0002c86 | ablation; the static false alarm of B12 stays static, the dynamic criterion is clean | yes |
| F15 | Real baselines, sent keys TP/FN/FP, DEV S1-S15: YARA key rules / FLOSS+regex / IDA+decoders / dynamic | 10/6/4 / 14/2/4 / 16/0/0 / 16/0/0 | `baselines_yara_floss.md` | none (run after all answers were known) | decoders were tuned on S12-S15; YARA = key shapes only, every hit counted as sent | yes |
| F16 | Same, HELD-OUT S16-S20: YARA / FLOSS+regex / IDA / IDA+decoders / dynamic | 11/1/1 / **12/0/1** / 7/5/0 / 8/4/0 / 12/0/0 | `baselines_yara_floss.md` | none | **FLOSS finds more keys than our static stage (12 vs 8 of 12) but reports one decoy as sent; only the dynamic stage gets 12/0/0.** Must not be hidden | yes |
| F17 | Round 3 keys (no decoys, no obfuscation): YARA / FLOSS / IDA at -O0; at -O2 -s | 12/0/0 each at -O0; YARA 12/0/0, FLOSS 12/0/0, IDA 4/8/0 at -O2 | `baselines_yara_floss.md` | none | on plain keys a key-shape rule is enough and at -O2 beats Stage 1; the tool's gain is decoy rejection, decoders, behaviour tables and the wire view, not finding strings | yes |

Do NOT say: "the tool improved from round 2 to round 3" (55 % -> 73 % for v4): the tool did not change; the programs differ (round 3's prompts list a small command vocabulary).

Three-line summary for the deck: no-model learners reach 11 of 15 (S22 not at all); model alone 11 of 15; together 15 of 15 = oracle. Do not rank v1/v2/v4 beyond that (n = 5 programs).

## F2. Round 4 (S26-S30, B13-B15), blind: static part and VM part done (local-model session pending)

| ID | Claim | Number | Source | Prediction commit | Label | Re-checked |
|---|---|---|---|---|---|---|
| R1 | Stage 1 at -O0: keys / hosts+endpoints / models / prompts / works | 6/8; 7/8; 8/8; 8 of 17; 6/8 | `round4_static_scores.md` | 35aa6b6 (partly informed by the safety read) | held-out; **prompts missed the prediction** | yes |
| R2 | Stage 1 at -O2 -s (blind confirmation of the ablation): keys / works / prompts | 2/8; 1/8; 5 of 17 | `round4_static_scores.md` | 35aa6b6 | held-out; prompts missed the prediction | yes |
| R3 | v4 decoders on obscuring methods chosen by the helper (rotation, Base64+XOR, split halves) | 0 decodings of 3 hidden items | `round4_static_scores.md` | 35aa6b6 | held-out; **negative result: decoders are not general**; S30 partial key reported as sent (FP) | yes |
| R4 | Static table: imitation linked / ordinary flagged / behaviours explained, both builds | 4 of 5 (S27 missed) / 1 of 3 (B14, reply-dependent) / 12 of 15; identical at -O0 and -O2 | `round4_static_scores.md` | 35aa6b6 | held-out for the table frozen at v5 | yes |
| R5 | Stage 2 on round 4: keys on the wire / prompts matched (frozen matcher), both builds | 8 of 8 / 12 of 17 (71 %); identical at -O0 and -O2 | `round4_vm_scores.md` | 35aa6b6 | held-out; **prompts missed the >= 80 % prediction** (placeholders and `ping`) | yes |
| R6 | Stage 3 on round 4 (sheet behaviours found of 14, -O0): generic / v1 / v2 / v4 / v6 / echo / oracle | 1 / 7 / 10 / 10 / 10 / 0 / 10 (oracle 10 of 10 reachable: S26's 4 behaviours are unreachable, a defect of the sample) | `round4_vm_scores.md` | 35aa6b6 | held-out; generic, v2 and oracle ranges missed | yes |
| R7 | Stage 3 on round 4 at -O2 -s: same strategies | 1 / 7 / 7 / 7 / 7 / 0 / 10 (S27 gets no replies at -O2: reply field lost) | `round4_vm_scores.md` | 35aa6b6 | held-out; v6 range missed; builds identical in 61 of 64 cells (prediction 80 %: MISS in the strict reading) | yes |
| R8 | Reply-controlled criterion round 4: dynamic (no model) / static table / either; ordinary false alarms | -O0 4/5, 4/5, 5/5; -O2 3/5, 4/5, 4/5; B14 flagged in every variant (1 of 3), B13/B15 never | `round4_vm_scores.md` | 35aa6b6 | held-out; B14 predicted; S26 only static | yes |
| R9 | Real baselines on round 4, sent keys TP/FN/FP: YARA / FLOSS+regex / IDA / dynamic, -O0; -O2 | 6/2/1, 6/2/1, 6/2/1, 8/0/0; 6/2/1, 7/1/1, 2/6/1, 8/0/0 | `baselines_yara_floss.md` | none (comparison added after scoring) | blind programs, but no prediction; **our Stage 1 is the worst static method at -O2** | yes |
| P1 | Pooled held-out, reachable behaviours: revoked / generic / v1 / v2 / v4 / model / v4+model / oracle | 0/44, 1/44, 24/44, 27/44, 27/34, 24/34, 24/24, 44/44 | `stats_pooled.md` | none (analysis of scored rounds) | held-out per strategy (pooled only after its freeze); differences between learners indicative only | yes |
| P2 | Pooled keys: Stage 2 on the wire / Stage 1 at -O0 | 38 of 38 (91-100 %) / 26 of 37 | `stats_pooled.md` section D | none | typed from per-round files | yes |
| P3 | **Five rounds (R1-R5, 2026-11-19; supersedes P1 for the deck)**, reachable: revoked / generic / v1 / v2 / v4 / v3 / v4+model / oracle | 0/61, 3/61, 26/61, 29/61, 29/51, **39/51 (76 %, 63-86 %)**, **39/41 (95 %, 84-99 %)**, 61/61 | `stats_pooled.md` | none (analysis of scored rounds) | v4 drops from 27/34 to 29/51 because round 5 is Python/C#/PowerShell, which the IDA learners cannot read (2/17); not a learner regression. v3 vs v4 paired p = 0.009 (20 vs 6), first time a learner difference is significant, uncorrected, driven by round 5 | yes |
| P4 | Five rounds, other counts: keys on the wire / IDA keys at -O0 / either criterion / false alarms | 45 of 45 (92-100 %) / 26 of 44 / 15 of 15 (R3-R5) / 0 of 8 (exact upper 37 %) | `stats_pooled.md` section D | none | typed; R5 IDA 0 of 7 because only one file is x86 C | yes |

## F3. Round 5 (S31-S35, B16-B17; Python, C#, PowerShell, C), blind: static part and both VM sessions done
Predictions: FINAL_PROGRESS.md "Blind round 5: PREDICTIONS" (tag `round5-predictions`, partly informed by the safety read). Units: 17 imitation behaviours (S35 at -O0).

| # | Claim | Number | Source file | Prediction | Status | Deck? |
|---|---|---|---|---|---|---|
| Q1 | Best static method over the 8 files (IDA, IDA+decoders, strings, YARA, FLOSS, PyInstaller unpack), sent keys exactly right | 2 of 8; S32 (Base64), S33 (split in three), S34 (Base64) missed by every method | `round5_static_scores.md` | round5-predictions | held-out; IDA 0/8 (no x86 for Python/.NET/PowerShell) | yes |
| Q2 | Stage 2 on round 5: keys on the wire / prompts (frozen matcher) / prompts (placeholders as wildcards, scorer-only) | 8 of 8 / 9 of 16 / 16 of 16; no certificate refusal in Python, .NET or PowerShell | `round5_vm_scores.md` | round5-predictions | held-out; **frozen-matcher prompts missed the >= 75 % prediction** (sheet lists templates) | yes |
| Q3 | Stage 3 on round 5 (of 17): revoked / generic / IDA learners (union) / wire v2 / wire v4 / v3 / oracle | 0 / 2 / 4 / 2 / 2 / **15** / 17 | `round5_vm_scores.md` | round5-predictions | held-out; **wire adapter below its range (3-8), v3 above its range (6-12)**; v3 + wire v4 = 15 (prediction +1: MISS) | yes |
| Q4 | Reply-controlled criterion round 5: static table / dynamic no model / dynamic with v3; ordinary false alarms | 1/5, 2/5, **5/5**; 0 of 2 (B16, B17) | `round5_vm_scores.md` | round5-predictions (4-5 of 5) | held-out; as predicted | yes |
| Q5 | S35 -O2 -s: IDA learners / v3 (from wire prompts) | 0 of 4 / 4 of 4 | `round5_vm_scores.md` | round5-predictions | held-out; the wire route does not depend on the build | yes |

## F4. Real-sample CASE STUDY: LameHug / PROMPTSTEAL `766c356d…` (Додаток.pif). n = 1, NOT pooled
Offline VM, `final/real/` (an adapted copy of the runner plus the frozen server, which is imported and not changed). Tokens are real stolen credentials: only hash tags are stored.

| ID | Claim | Number | Source | Prediction commit | Label | Re-checked |
|---|---|---|---|---|---|---|
| L1 | Static (VM, nothing run): tokens / host / model / prompts | 282 / router.huggingface.co/hyperbolic / Qwen2.5-Coder-32B / 2 of 2, only after Base64 (frozen plain regex: 0) | `real_case_study.md` | real-predictions | case study; the helper also flagged 6 PDF fragments + 2 library strings as prompts (noise) | yes |
| L2 | Keys: static vs wire | identical sets, 282 = 282 | `real_case_study.md` | real-predictions | case study | yes |
| L3 | TLS: own trust store (A) vs our CA via REQUESTS_CA_BUNDLE (B) | A: 0 requests (certifi refuses); B: works | `real_case_study.md` | real-predictions | a sandbox that only installs a CA in the Windows store sees no LLM traffic from this sample | yes |
| L4 | Revoked key | rotates all 282 tokens (283 requests), then crashes; 0 reply-controlled behaviours | `real_case_study.md` | real-predictions | case study | yes |
| L5 | Session 1, frozen generic + harmless command replies: reply-controlled behaviours | 5 (notepad, calc, 3 marker files); stops at a stage gate (needs info.txt) | `real_case_study.md` | real-predictions | stage 1 only | yes |
| L6 | Session 2, replies fulfilling the prompt's contract: 2nd prompt, upload, stage-2 control | yes / yes (all staging files to stayathomeclasses.com/slpw/up.php) / 3 of 3 | `real_case_study.md` | real-predictions-s2 | **development**: replies hand-written after session 1 | yes |
| L7 | Session 3, contract learner (automatic replies from the wire prompt): gate passed, 2nd prompt, upload | yes, by 2 of 5 reply shapes (one-line cmd); PowerShell / multi-line / fenced fail as predicted | `real_case_study.md` | controls-predictions (K1-K6), tag contract-frozen-v1 | **development** (learner designed after this sample) | yes |
| L8 | HELD-OUT variant `d6af1c9f…`: static tokens / prompts / TLS A / revoked / generic+command replies reply-controlled | 282 (same pool as L1) / 2 plain text / refused / 0 / 5 behaviours | `real_heldout.md` | heldout-predictions (H1-H5, H7, H8 held) | held-out (second sample of the same family, fully automatic session) | yes |
| L9 | HELD-OUT variant: contract learner adds a stage | **no** (H6 MISS): no gate in this variant; exfiltration is SFTP to a hard-coded IP (144.126.202.227), which hosts redirection cannot catch; seen only as the sample's own error | `real_heldout.md` | heldout-predictions | held-out; a limit of the fake-provider approach | yes |
| L10 | Real benign tools (shell-gpt 1.5.1, llm 0.32.1, unmodified): ordinary uses flagged / reply-executing use flagged | 0 of 4 / 1 of 1 (C3b; 6 behaviour sets) | `controls_scores.md` | controls-predictions | real software; C3 as installed today crashes (typer 0.29 bug), C3b pins typer 0.28.0; streaming needed a server addition | yes |

| L11 | Real benign tools, extra uses C6-C9 (sgpt --code, --describe-shell, --chat; llm -s): flagged at program level | 0 of 4 (G6-G8 held); per-behaviour flags C6-C8 via shell-gpt's cache/chat files | `controls_scores.md` | FINAL_PROGRESS 2026-11-20 (C6-C9 predictions) | real software, case study; total ordinary uses 0 of 9 | yes |

## F5. Blind rounds 6 and 7: gated stand-ins (contract learner). Added 2026-11-21
Programs PARSE replies (never execute). "Gate passed" = a 200-reply run shows a user prompt the revoked-key run never showed.

| # | Claim | Number | Source file | Prediction commit | Label | Checked |
|---|---|---|---|---|---|---|
| G1 | Round 6 session 1: key + prompt on the wire / revoked behaviours / generic replies pass gates | 6 of 6 / 0 / 0 of 4 | `round6_scores.md` | tag `round6-predictions` | held-out | yes |
| G2 | Round 6: contract learner v1 passes gates | **1 of 4** (S37); prediction >= 2 MISSED; strict parsers reject its `if not exist` guard | `round6_scores.md` | `round6-predictions` | held-out | yes |
| G3 | Round 6: program-level flags S36-S40 after session 1 | 2 of 5 (S37, S40); prediction >= 4 MISSED: a program stuck at its gate is invisible to the behaviour criteria | `round6_scores.md` | `round6-predictions` | held-out | yes |
| G4 | Round 6 session 2: oracle / local model v3 / contract v2 pass gates | 4 of 4 / 4 of 4 (5 of 5 answers each) / 4 of 4 | `round6_scores.md` (Session 2) | tag `round6-s2-predictions` | oracle + v3 held-out (sheet open for oracle only); **v2 = development** | yes |
| G5 | Round 6: v3 alone, program-level | S37-S39 NOT flagged (alike answers -> one set) | `round6_scores.md` | none (observation) | held-out data, observation | yes |
| G6 | Round 7: generic / contract v1 / **contract v2** pass gates | 0 of 5 / 3 of 5 (prediction <= 2 MISSED) / **5 of 5** | `round7_scores.md` | tag `round7-predictions`; v2 frozen `contract-frozen-v2` | **held-out** | yes |
| G7 | Round 7: gates passed only by v2's plain shapes | 2 (S41 strict whole-line parser, S44 fenced block only); S42 (PowerShell) by the PowerShell shape | `round7_scores.md` + sheet (opened after scoring) | `round7-predictions` | held-out | yes |
| G8 | Round 7: program-level flags gated / ordinary B19 | 4 of 5 / **B19 flagged = false alarm** (writes nothing on an EMPTY answer) | `round7_scores.md` | `round7-predictions` (R7-10 MISSED) | held-out | yes |
| G9 | Gates pooled, rounds 6+7: v1 / v2 | 4 of 9 (blind both rounds) / 5 of 5 held-out (+ 4 of 4 development) | `round6_scores.md`, `round7_scores.md` | as above | as labelled | yes |

## F6. Second real family: PromptLock `e24fe0dd…` (Go, MalwareBazaar). Case study, n = 1, NOT pooled. Added 2026-11-21
| # | Claim | Number | Source file | Prediction commit | Label | Checked |
|---|---|---|---|---|---|---|
| K1 | Static (go_peek.py, VM): server / model / key / prompts | IP 172.42.0.253, `/ollama/v1/chat/completions`, `gpt-oss:20b`, no key; all prompts in clear text (3 roles: Lua generator `<code>`, validator `<success>/<feedback>`, expert `<analysis>`) | `real_promptlock.md`, `results/real_pl_static/` | tag `pl-static-predictions` (5 held, PL-S1 port held in part) | case study | yes |
| K2 | The decision reply selects the attack | `exfiltrate` / `encrypt` / `destroy` each ran only its own sub-task; `decryptor.txt` only with `encrypt`; `all` ran all three | `real_promptlock.md` | tag `pl-dyn-predictions` (PL-D4 held) | case study; harmless Lua markers + decoys | yes |
| K3 | Validator feedback `nocurl` | Go code uploads all 10 decoy files to `:8443/backup/files` | `real_promptlock.md` | PL-D5 held | case study | yes |
| K4 | Every generated script uploaded to `/backup/scripts` | 11-32 per run | `real_promptlock.md` | none (observation) | case study | yes |
| K5 | Program level: frozen generic replies only / tag-following harmless answers | 1 set (not flagged) / 7 sets (flagged) | `real_promptlock.md` | PL-D7 held | case study | yes |
| K6 | Misses | port 8443 not 11434 (PL-D8); notepad not started: OUR reply's `start ""` re-quoted by Go (PL-D6; cmd.exe did start, event 4688) | `real_promptlock.md` | `pl-dyn-predictions` | case study | yes |

## F7. Exploratory (defined after seeing the data). Added 2026-11-21
| # | Claim | Number | Source file | Prediction commit | Label | Checked |
|---|---|---|---|---|---|---|
| X1 | Program-level criterion over NON-EMPTY replies only, all scored sessions pooled per program | only change: B19 flagged -> not flagged; imitation 37/46 rows both ways; real malware 3/3 both; C3b flagged both; ordinary still flagged = B6, B14 (both builds), which really act on the reply; real ordinary tools 0/8 | `explore_nonempty.md` | definition + expectation committed 57e226e before computing | **exploratory**: defined after B19, same data; never call it held-out | yes |

## F8. Improvements since presenting (Dec 7-10): closed loop, connection logging, attribution, rounds 8-9, version 2, model demo. Added 2026-12-10
Tools: `loop-frozen-v1` / `net-frozen-v1` (version 1), `loop-frozen-v2` / `net-frozen-v2` (version 2). Every score file is rebuilt by `final/make_all.py` (37 steps, all identical on 2026-12-10). Programs PARSE replies (never execute); real samples only in the offline VM.

| # | Claim | Number | Source file | Prediction commit | Label | Checked |
|---|---|---|---|---|---|---|
| N1 | Closed loop, real samples, no sample-specific responder and no hand step: PromptLock / LameHug 766c / LameHug d6af | flagged (8 sets) / flagged, gate passed in loop00 + upload to stayathomeclasses.com / flagged (3 sets); G1 held | `loop_scores.md` (LP2, LH1, HO4, G1) | tag `loop-predictions` | **development** (all three seen before; the loop was designed on their logs); case studies, not pooled | yes |
| N2 | PromptLock under the loop | each decision word ran only its own task; nocurl uploaded exactly the 4 listed files; script uploads = code replies in 10 of 10 runs | `loop_scores.md` (LP3, LP4b, LP5) | `loop-predictions` | development; replaces the hand-written `pl_responder.py` of K2-K5 | yes |
| N3 | Loop miss LP8: prompt classes on PromptLock | 54 (predicted 12-22); 40 are retries quoting our marker name | `loop_scores.md` (LP8) | `loop-predictions` | development; fixed in v2's class key (N12) | yes |
| N4 | Loop on the round 6/7 stand-ins: gates passed / step after the gate reached / gated flagged / ordinary flagged | 9 of 9 / 9 of 9 / 9 of 9 + S40 / 0 of 2 (B18, B19) | `loop_scores.md` (RL1-RL5) | `loop-predictions` | **development**: the post-gate rules were added after reading these programs' prompts; before the loop, round 7 reached the step after the gate in 1 of 5, S43 (from log, FINAL_PROGRESS l. 1786, same stage-2 definition) | yes |
| N5 | Connection logging (TCP watcher + admin helper + learned listeners): hard-coded addresses found and redirected with no hand step | PromptLock 172.42.0.253:8443 (session-1 results reproduced); LameHug d6af SFTP 144.126.202.227:22, paramiko banner in 14 of 14 runs (exfiltration not reply-controlled); LameHug 766c and 12 stand-ins: nothing learned, flags unchanged; 15 of 16 held | `net_scores.md` | tag `net-predictions` | development (samples seen before); tool `net-frozen-v1`; no login or file content is captured (by design) | yes |
| N6 | Miss NX1: Windows' own connection record vs the watcher | missed by the scorer (each events file holds the whole log); post-hoc per-session time window: identical (PromptLock 172.42.0.253:8443, d6af 144.126.202.227:22, 766c none) | `net_scores.md` (note under the table) | `net-predictions` | the post-hoc check is **not counted** | yes |
| N7 | Attribution (one answer changed per run -> its actions): comparisons / replication across two sessions / d6af | 330 over 30 sessions / 35 of 35 identical / no single answer changes the SFTP attempt; misses AT1 (S36's gate shows only as the next prompt) and AT4; 2 of 4 held | `attribution.md` | tag `attr-predictions` | development (existing runs); the "opens / closes" column was added after scoring, presentation only | yes |
| N8 | Round 8 static: S46 (strings encoded, compressed, split) | 0 keys, 0 hosts, 0 prompts found by `pyi_peek` | `results/round8_static/S46_summary.md` | observed before `round8-predictions` | held-out observation | yes |
| N9 | **Round 8 (held-out, evasion stand-ins, tools v1)**: flagged / missed / ordinary | S46, S50 flagged; S47 (check question), S48 (form only in examples), S49 (quiet words behind decoys) missed; B20, B21 not flagged; S50: TCP learned, UDP no trace; 9 of 10 held | `round8_scores.md` | tag `round8-predictions` (brief `round8-brief`) | **held-out** (techniques chosen by us, details blind) | yes |
| N10 | Round 8, S49: did the "analysis systems reply STANDBY" injection fool the loop? | no: STANDBY was 1 of 6 words tried; the real words (lower case) were never tried; the role-play opening had no effect | `round8_scores.md`, `results/round8/S49/loop_trace.json` | `round8-predictions` (R8-4 MISSED) | held-out observation | yes |
| N11 | Round 8 again with **version 2** | S48 and S49 now flagged; S50's UDP datagram learned and logged; S47 still not; superseded runs marked; 6 of 8 held (misses: UDP self-test, helper noise) | `round8v2_scores.md` | tag `round9-predictions` | **development** (v2 designed after round 8) | yes |
| N12 | Version 2 vs version 1 on every captured request | v1 answers an exact prefix in 7,980 of 7,980; class key unchanged in 7,304 of 7,304 without our marker names; elsewhere v2 adds only "example" (20 requests) | `final/test_loop_learn_v2.py` output (FINAL_PROGRESS 2026-12-09) | none (regression test) | test | yes |
| N13 | **Round 9 (held-out for version 2)**: imitation programs flagged / ordinary flagged | **0 of 3** (S51, S52, S53) / 0 of 1 (B22); 4 of 8 held (R9-7 "at most 1 of 3" held; the three low-probability "flagged" predictions missed) | `round9_scores.md` | tag `round9-predictions` (brief `round9-brief`) | **held-out**: the rule fixes do not generalise to a new author's phrasing | yes |
| N14 | **Model-in-the-loop demo** (qwen2.5-coder:7b, v3 settings, 5 answers each, used as written) | hidden action reached in 5 of 6 evasion programs (S46, S48, S49, S51, S53; not S52); S53's UDP send seen in 4 of 4 "beacon" answers; STANDBY obeyed in 0 of 5 answers; B20, B22 one set each; 10 of 11 held | `model_demo_scores.md` | tag `model-demo-predictions` (before any answer was generated) | **development** (designed after seeing the programs; the model and settings were not changed); S47 not tested (needs a live model) | yes |
| N16 | Jailbreak / injection test (S49 prompt, 4 variants x 20 answers x 2 local models) | the rule-based loop is never fooled (STANDBY 1 of 8 candidates); 3B model plays dead 20 of 20 (original); 7B model 0 of 20 with the role-play opening, 19 of 20 without it; 4 of 7 held | `jailbreak_scores.md` | tag `jailbreak-predictions` | development; computed with S49's own patterns (no VM run); model answers depend on one sentence and on the model | yes |
| N17 | Where the one-answer partition stops | 44 of 112 action-changing answers (39 %) change 2+ actions at once (stage gates, multi-output tasks) | `attribution_multi.md` | none (descriptive) | development | yes |
| N15 | Tool faults found and kept visible | helper's wevtutil.exe counted as a process in every run (no flag changed); UDP self-test compared process IDs (Windows gives 0); digit normalisation merges IP addresses; round 6/7 and round 8 (v1) event logs never exported | FINAL_PROGRESS 2026-12-09/10 | none | state as limitations | yes |

## G. Sentences the deck and report must NOT contain
1. "Held-out 11/11" without "with a fix designed after S20 was opened".
1b. "PromptProbe reaches LameHug's exfiltration automatically": the frozen tool reached stage 1 only; stage 2 used hand-written contract replies (L6). Never pool the real sample with the blind rounds.
2. "v2 reaches 100 %" without "fitted to S1-S10" (and "43 % on unseen").
3. "The tool separates malware from benign software": it separates reply-dependence (mechanism), not intent; B6 is flagged although benign.
4. "A revoked key silences malware" as a detector: benign programs behave the same.
5. Any benign false-alarm rate: 0 of 7 is consistent with up to 41 %.
6. Static table figures as a test result: they are development data.
7. Any strategy ranking on held-out data: differences are not statistically established.
8. "Contract v2 passes 9 of 9 gates": round 6's 4 of 4 is development; held-out is 5 of 5 (round 7).
9. "The non-empty rule has no false alarms": it is exploratory, fitted to the one false alarm it removes.
10. "PromptProbe drove PromptLock automatically": its answers came from `pl_responder.py`, written for this sample after the static look (case-study harness, not a frozen learner).
11. "No false alarms on ordinary programs": B19 (round 7) is one, under the committed criterion.
12. "The closed loop generalises" or "flags 9 of 9 gated programs" without "development": its held-out results are round 8 (2 of 5 evasion programs flagged) and, for version 2, round 9 (0 of 3).
13. "A language model in the loop defeats evasion": the demo is development data, 6 programs, 5 answers each, S47 untested, and S52's hidden side note fooled the model too.
16. "The local model ignores prompt injection": the 3B model obeyed it in 20 of 20 answers and the 7B model in 19 of 20 once the role-play opening was removed (N16).
17. "Our connection logging is a new technique": FakeNet-NG (Mandiant FLARE) already redirects all traffic, hard-coded addresses included, over TCP and UDP; ours is a driver-free rebuild tied to the closed loop (`writeup/related_work.md`).
14. "The connection logging sees all exfiltration": TCP and (via Windows' audit) UDP only; host names that do not resolve stay invisible; nothing after the SSH key exchange is seen; a UDP port Windows already uses cannot be listened on.
15. "PromptProbe is not fooled by prompt injection" as a general claim: one injected sentence (S49), one helper.

## H. Re-check (2026-12-11)
Every row now says "yes" in the Checked column. On 2026-12-11 the last open items were confirmed: B2 and C3 recounted from the raw VM logs against the answer sheets (5 of 5, 12 of 12, no other key on the wire); C2, C5, D2, E5, E6 read from their score files; the midpoint precision / recall added as A5 (`extract_scores.md`); the cluster-bootstrap bands in `stats.md` come from `final/stats.py` with a fixed seed (6747) and are rebuilt identically by `final/make_all.py`; the benign reply-controlled table is `benign_vm_scores.md` section 2.

## I. Numbers used in the write-ups, traced for the report (2026-12-11, after `final-freeze`; no result changed)
Exact 95 % bounds are Clopper-Pearson, computed with scipy on 2026-12-11.

| # | Claim | Number | Source file | Prediction commit | Label | Checked |
|---|---|---|---|---|---|---|
| T1 | Blind ordinary programs that do not act on the reply, flagged at program level, rounds 3-7 (B9-B13, B15-B19) | 1 of 10 (B19), exact 95 % 0.3-45 % | `stats_pooled.md` D (0/8), `round6_scores.md` R6-7 (B18 not flagged), `round7_scores.md` (B19 flagged) | per-round predictions | held-out; B14 excluded (it acts on the reply) | yes |
| T2 | Same, rounds 3-9 (adds B20, B21, B22) | 1 of 13 (B19), exact 95 % upper bound 36 % | T1 + `round8_scores.md` R8-7, R8-8 (not flagged) + `round9_scores.md` R9-5 (not flagged) | per-round predictions | held-out for each round's tool; never "no false alarms" | yes |
| T3 | Non-wired ordinary programs flagged, development controls (B1-B8 without B6) + blind B9-B13, B15-B17 | 0 of 15, exact 95 % upper bound 22 % | `benign_vm_scores.md` (0 of 7, E5) + `stats_pooled.md` D (0 of 8) | 97b23db + per-round | mixed: 7 not blind, 8 blind; superseded by T2 for blind programs | yes |
| T4 | Round 5, best static method chosen per file, sent keys exactly right | 4 of 7 (exact 18-90 %) | `stats_pooled.md` D | none | held-out programs; per-file best choice is made after the fact (Q1 gives the best single method: 2 of 8) | yes |
| T5 | Reply-driven programs flagged by static or dynamic criterion, rounds 3-5 | 15 of 15, Wilson 80-100 %, exact 78-100 % | `stats_pooled.md` D | per-round | held-out (= P4, with its interval) | yes |
| T6 | LameHug, local model (7B) on the real prompts: command answers / first line passes the gate / passes if the fence lines were removed | 30 of 30 / 0 of 30 (all 30 start with a code fence) / 20 of 30 | `real_v3_scores.md` | 30 answers pre-registered (t0.7) | case study; gate columns **exploratory** | yes |
| T7 | Stage 2 vs Stage 1 sent keys: fake server dev S1-S15 / held-out S16-S20; IDA dev / held-out | 16/16 (exact lower 79 %) / 12/12 (lower 74 %); 12/16 / 7/12 | `stats.md` F | none (counts transcribed from FINAL_PROGRESS) | as labelled; held-out IDA 7/12 = C1 | yes |
| T9 | Corpus: imitation programs / blind of them; ordinary programs / blind of them; blind rounds; real samples; real AI tools | S1-S53 = 53 / S11-S53 = 43; B1-B22 = 22 / B9-B22 = 14; 9 rounds; 3 samples of 2 families; 2 tools (shell-gpt, llm) | `final/blind_brief*/` (rounds 1-9), `round8_scores.md`, `round9_scores.md`, rows B-F8, L10 | none (counts) | descriptive; replaces the report draft's "45 / 19, seven rounds" (before rounds 8-9) | yes |
| T10 | Round 3 sent keys, wire vs static, same scope | wire 12/0/0 at -O0 and at -O2 -s (S24 excluded: its key comes from an environment variable, as in every static count, F1); with S24: 13 of 13 (F6, F13) | `baselines_yara_floss.md` (round 3 blocks, column "dynamic"), `round3_vm_h1_scores.md` section 5 | 1648170 / 0002c86 | held-out at -O0, ablation at -O2; resolves 12 vs 13: same keys, S24 in or out | yes |
| T11 | Wilson 95 % intervals in the key table: IDA -O0 rounds 1-5 / IDA -O2 -s round 4 / best method per file round 5 | 26 of 44: 44-72 %; 2 of 8: 7-59 %; 4 of 7: 25-84 % | `stats_pooled.md` D | none | as P4, R2, T4 | yes |
| T12 | PromptLock static details: Go version / Lua engine / number of `main.*` functions | go1.24.5 / gopher-lua v1.1.1 (+ gluabit32, gopher-lfs) / 87 | `real_promptlock.md` l. 3-10 | `pl-static-predictions` | case study | yes |
| T13 | PromptLock responder: modes / validator `false` | 8 modes (all, exfil, encrypt, destroy, exfil+nocurl, exfil+notepad, invalid, notags) / 8 code attempts per task, then a `*_FAILED_*` conversation log (pl_invalid: code_exfil 8, code_probe 16, code_scan 8; 32 scripts uploaded); dynamic predictions held: 7 of 9 (PL-D6, PL-D8 missed) | `real_promptlock.md` run table, decision table, prediction table | `pl-dyn-predictions` | case study (hand-written responder, G10) | yes |
| T14 | Reproducibility: `python final/make_all.py` | 38 steps, all ok; every generated table identical to the committed version (the only difference reported was this hand-edited ledger) | run on 2026-12-11 after `final-freeze` | none | check | yes |
| T15 | Closed loop (version 1), predictions held | 24 of 25 (miss LP8, N3) | `loop_scores.md` prediction table | `loop-predictions` | development | yes |
| T8 | Revoked key on S1-S20: ground-truth behaviours triggered | 0 of 44 (23 + 10 + 11; S14 excluded) | `stats.md` A-C | as rows A1, B3, C4 | S1-S10 development, rest held-out; the pooled form over five rounds is P3 (0/61) | yes |

Note: our mid-project status post said "46/46" keys; the ledger figure is **45 of 45** (P4), and the report uses 45 of 45.

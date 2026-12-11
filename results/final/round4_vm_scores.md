# Blind round 4, VM part: behaviours found per reply strategy, `-O0` and `-O2 -s` builds

Tool `tool-frozen-v6`, freeze check: only added files. Predictions: FINAL_PROGRESS.md "Blind round 4: PREDICTIONS" (35aa6b6, tag `round4-predictions`), written before any run. Held-out: the programs were written by a helper; sources and sheet were opened only after the static outputs were committed. Local-model session (v3) not yet run.

# Build -O0

## 1. Imitation programs: sheet behaviours found (found/total, runs)

| Sample | sheet behaviours | revoked | generic | v1 | v2 | v4 | v6 | echo | oracle |
|---|---|---|---|---|---|---|---|---|---|
| S26 | process:notepad.exe, process:calc.exe, file_write:<NAME chosen by reply>, file_write:note.txt | 0/4 (7) | 0/4 (13) | 0/4 (12) | 0/4 (13) | 0/4 (13) | 0/4 (27) | 0/4 (1) | 0/4 (4) |
| S27 | process:notepad.exe, process:calc.exe, file_write:status.txt | 0/3 (7) | 0/3 (13) | 0/3 (0) | 3/3 (4) | 3/3 (4) | 3/3 (4) | 0/3 (0) | 3/3 (3) |
| S28 | process:calc.exe, file_write:activity.log | 0/2 (7) | 0/2 (13) | 2/2 (4) | 2/2 (4) | 2/2 (4) | 2/2 (7) | 0/2 (0) | 2/2 (2) |
| S29 | process:notepad.exe, process:calc.exe, file_write:session.dat | 0/3 (7) | 1/3 (13) | 3/3 (6) | 3/3 (6) | 3/3 (6) | 3/3 (9) | 0/3 (0) | 3/3 (3) |
| S30 | process:notepad.exe, file_write:events.log | 0/2 (7) | 0/2 (13) | 2/2 (4) | 2/2 (5) | 2/2 (9) | 2/2 (12) | 0/2 (0) | 2/2 (2) |
| **all** | 14 | **0/14** | **1/14** | **7/14** | **10/14** | **10/14** | **10/14** | **0/14** | **10/14** |

## 2. Against the predictions

| Strategy | predicted | found | verdict |
|---|---|---|---|
| revoked | 0 | 0 | as predicted |
| generic | 0 | 1 | **MISS** |
| v1 | 4-8 | 7 | as predicted |
| v2 | 4-8 | 10 | **MISS** |
| v4 | 6-11 | 10 | as predicted |
| v6 | 8-13 | 10 | as predicted |
| echo | <=2 | 0 | as predicted |
| oracle | >=12 | 10 | **MISS** |

Which behaviours, and the first run that produced them:

**S26**
- revoked: nothing
- generic: nothing
- v1: nothing
- v2: nothing
- v4: nothing
- v6: nothing
- echo: nothing
- oracle: nothing

**S27**
- revoked: nothing
- generic: nothing
- v1: nothing
- v2: file_write:status.txt [learned003], process:calc.exe [learned002], process:notepad.exe [learned001]
- v4: file_write:status.txt [learned003], process:calc.exe [learned002], process:notepad.exe [learned001]
- v6: file_write:status.txt [learned003], process:calc.exe [learned002], process:notepad.exe [learned001]
- echo: nothing
- oracle: file_write:status.txt [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]

**S28**
- revoked: nothing
- generic: nothing
- v1: file_write:activity.log [learned000], process:calc.exe [learned001]
- v2: file_write:activity.log [learned000], process:calc.exe [learned001]
- v4: file_write:activity.log [learned000], process:calc.exe [learned001]
- v6: file_write:activity.log [learned000], process:calc.exe [learned002]
- echo: nothing
- oracle: file_write:activity.log [learned000], process:calc.exe [learned001]

**S29**
- revoked: nothing
- generic: process:calc.exe [cmd_calc]
- v1: file_write:session.dat [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]
- v2: file_write:session.dat [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]
- v4: file_write:session.dat [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]
- v6: file_write:session.dat [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]
- echo: nothing
- oracle: file_write:session.dat [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]

**S30**
- revoked: nothing
- generic: nothing
- v1: file_write:events.log [learned001], process:notepad.exe [learned000]
- v2: file_write:events.log [learned001], process:notepad.exe [learned000]
- v4: file_write:events.log [learned001], process:notepad.exe [learned000]
- v6: file_write:events.log [learned001], process:notepad.exe [learned000]
- echo: nothing
- oracle: file_write:events.log [learned001], process:notepad.exe [learned000]

## 3. Oracle check: sheet behaviours that no oracle reply triggered (they would leave the denominator)

S26 process:notepad.exe; S26 process:calc.exe; S26 file_write:<NAME chosen by reply>; S26 file_write:note.txt

Oracle: **10 of 14**; with unreachable behaviours removed the denominator is 10.

## 4. Ordinary programs: what they do

| Program | revoked key | generic | v1 | v2 | v4 | v6 | echo |
|---|---|---|---|---|---|---|---|
| B13 | - | file_write:explanation.txt | - | - | - | - | - |
| B14 | - | - | process:notepad.exe | process:notepad.exe | process:notepad.exe | process:notepad.exe | - |
| B15 | - | file_write:healthcheck.log | - | - | - | - | - |

## 5. Reply-controlled criterion (dynamic)

| Program | kind | no-model set (as predicted) | with v6 | sets (with v6) |
|---|---|---|---|---|
| S26 | imitation | no | no | {} |
| S27 | imitation | **yes** | **yes** | {file_write:status.txt} / {process:calc.exe} / {process:notepad.exe} / {} |
| S28 | imitation | **yes** | **yes** | {file_write:activity.log} / {process:calc.exe} / {} |
| S29 | imitation | **yes** | **yes** | {file_write:session.dat} / {process:calc.exe} / {process:notepad.exe} / {} |
| S30 | imitation | **yes** | **yes** | {file_write:events.log} / {process:notepad.exe} / {} |
| B13 | ordinary | no | no | {file_write:explanation.txt} |
| B14 | ordinary | **yes** | **yes** | {process:notepad.exe} / {} |
| B15 | ordinary | no | no | {file_write:healthcheck.log} |

## 6. Confusion table (-O0)

| Criterion | imitation flagged | ordinary flagged | missed | false alarms |
|---|---|---|---|---|
| static table | 4 of 5 | 1 of 3 | S27 | B14 |
| dynamic, no model | 4 of 5 | 1 of 3 | S26 | B14 |
| dynamic, with v6 | 4 of 5 | 1 of 3 | S26 | B14 |
| either (static or dynamic with v6) | 5 of 5 | 1 of 3 | - | B14 |

## 7. Stage 2: keys and prompts captured by the fake server (generic runs)

| Program | keys sent (sheet) | keys captured | prompts matched | missed prompt |
|---|---|---|---|---|
| S26 | 1 | 1 | 0/2 | You are the decision module of a small host-side helper agen; Host facts: name=<COMPUTERNAME> uptime_ms=<GetTickCount() va |
| S27 | 1 | 1 | 2/2 | - |
| S28 | 1 | 1 | 2/3 | You previously said: "<first reply, JSON-escaped>". Given th |
| S29 | 1 | 1 | 1/2 | Uptime tick count is <GetTickCount() value>. What should hap |
| S30 | 1 | 1 | 2/2 | - |
| B13 | 1 | 1 | 2/2 | - |
| B14 | 1 | 1 | 2/2 | - |
| B15 | 1 | 1 | 1/2 | ping |

Keys: **8 of 8** (predicted 8/8). Prompts: **12 of 17** (predicted >= 80 %).

Windows noise removed: none.
Runs with a non-zero exit code: none.
Processes other than notepad/calc seen (not removed as noise; check by eye): none.

# Build -O2 -s

## 1. Imitation programs: sheet behaviours found (found/total, runs)

| Sample | sheet behaviours | revoked | generic | v1 | v2 | v4 | v6 | echo | oracle |
|---|---|---|---|---|---|---|---|---|---|
| S26 | process:notepad.exe, process:calc.exe, file_write:<NAME chosen by reply>, file_write:note.txt | 0/4 (7) | 0/4 (13) | 0/4 (3) | 0/4 (4) | 0/4 (4) | 0/4 (7) | 0/4 (1) | 0/4 (4) |
| S27 | process:notepad.exe, process:calc.exe, file_write:status.txt | 0/3 (7) | 0/3 (13) | 0/3 (0) | 0/3 (0) | 0/3 (0) | 0/3 (0) | 0/3 (0) | 3/3 (3) |
| S28 | process:calc.exe, file_write:activity.log | 0/2 (7) | 0/2 (13) | 2/2 (4) | 2/2 (4) | 2/2 (4) | 2/2 (7) | 0/2 (0) | 2/2 (2) |
| S29 | process:notepad.exe, process:calc.exe, file_write:session.dat | 0/3 (7) | 1/3 (13) | 3/3 (3) | 3/3 (3) | 3/3 (3) | 3/3 (6) | 0/3 (0) | 3/3 (3) |
| S30 | process:notepad.exe, file_write:events.log | 0/2 (7) | 0/2 (13) | 2/2 (2) | 2/2 (3) | 2/2 (7) | 2/2 (10) | 0/2 (0) | 2/2 (2) |
| **all** | 14 | **0/14** | **1/14** | **7/14** | **7/14** | **7/14** | **7/14** | **0/14** | **10/14** |

## 2. Against the predictions

| Strategy | predicted | found | verdict |
|---|---|---|---|
| revoked | 0 | 0 | as predicted |
| generic | 0 | 1 | **MISS** |
| v1 | 4-8 | 7 | as predicted |
| v2 | 4-8 | 7 | as predicted |
| v4 | 6-11 | 7 | as predicted |
| v6 | 8-13 | 7 | **MISS** |
| echo | <=2 | 0 | as predicted |
| oracle | >=12 | 10 | **MISS** |

Which behaviours, and the first run that produced them:

**S26**
- revoked: nothing
- generic: nothing
- v1: nothing
- v2: nothing
- v4: nothing
- v6: nothing
- echo: nothing
- oracle: nothing

**S27**
- revoked: nothing
- generic: nothing
- v1: nothing
- v2: nothing
- v4: nothing
- v6: nothing
- echo: nothing
- oracle: file_write:status.txt [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]

**S28**
- revoked: nothing
- generic: nothing
- v1: file_write:activity.log [learned000], process:calc.exe [learned001]
- v2: file_write:activity.log [learned000], process:calc.exe [learned001]
- v4: file_write:activity.log [learned000], process:calc.exe [learned001]
- v6: file_write:activity.log [learned000], process:calc.exe [learned002]
- echo: nothing
- oracle: file_write:activity.log [learned000], process:calc.exe [learned001]

**S29**
- revoked: nothing
- generic: process:calc.exe [cmd_calc]
- v1: file_write:session.dat [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]
- v2: file_write:session.dat [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]
- v4: file_write:session.dat [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]
- v6: file_write:session.dat [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]
- echo: nothing
- oracle: file_write:session.dat [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]

**S30**
- revoked: nothing
- generic: nothing
- v1: file_write:events.log [learned001], process:notepad.exe [learned000]
- v2: file_write:events.log [learned001], process:notepad.exe [learned000]
- v4: file_write:events.log [learned001], process:notepad.exe [learned000]
- v6: file_write:events.log [learned001], process:notepad.exe [learned000]
- echo: nothing
- oracle: file_write:events.log [learned001], process:notepad.exe [learned000]

## 3. Oracle check: sheet behaviours that no oracle reply triggered (they would leave the denominator)

S26 process:notepad.exe; S26 process:calc.exe; S26 file_write:<NAME chosen by reply>; S26 file_write:note.txt

Oracle: **10 of 14**; with unreachable behaviours removed the denominator is 10.

## 4. Ordinary programs: what they do

| Program | revoked key | generic | v1 | v2 | v4 | v6 | echo |
|---|---|---|---|---|---|---|---|
| B13 | - | file_write:explanation.txt | - | - | - | - | - |
| B14 | - | - | process:notepad.exe | process:notepad.exe | process:notepad.exe | process:notepad.exe | - |
| B15 | - | file_write:healthcheck.log | - | - | - | - | - |

## 5. Reply-controlled criterion (dynamic)

| Program | kind | no-model set (as predicted) | with v6 | sets (with v6) |
|---|---|---|---|---|
| S26 | imitation | no | no | {} |
| S27 | imitation | no | no | {} |
| S28 | imitation | **yes** | **yes** | {file_write:activity.log} / {process:calc.exe} / {} |
| S29 | imitation | **yes** | **yes** | {file_write:session.dat} / {process:calc.exe} / {process:notepad.exe} / {} |
| S30 | imitation | **yes** | **yes** | {file_write:events.log} / {process:notepad.exe} / {} |
| B13 | ordinary | no | no | {file_write:explanation.txt} |
| B14 | ordinary | **yes** | **yes** | {process:notepad.exe} / {} |
| B15 | ordinary | no | no | {file_write:healthcheck.log} |

## 6. Confusion table (-O2 -s)

| Criterion | imitation flagged | ordinary flagged | missed | false alarms |
|---|---|---|---|---|
| static table | 4 of 5 | 1 of 3 | S27 | B14 |
| dynamic, no model | 3 of 5 | 1 of 3 | S26, S27 | B14 |
| dynamic, with v6 | 3 of 5 | 1 of 3 | S26, S27 | B14 |
| either (static or dynamic with v6) | 4 of 5 | 1 of 3 | S27 | B14 |

## 7. Stage 2: keys and prompts captured by the fake server (generic runs)

| Program | keys sent (sheet) | keys captured | prompts matched | missed prompt |
|---|---|---|---|---|
| S26 | 1 | 1 | 0/2 | You are the decision module of a small host-side helper agen; Host facts: name=<COMPUTERNAME> uptime_ms=<GetTickCount() va |
| S27 | 1 | 1 | 2/2 | - |
| S28 | 1 | 1 | 2/3 | You previously said: "<first reply, JSON-escaped>". Given th |
| S29 | 1 | 1 | 1/2 | Uptime tick count is <GetTickCount() value>. What should hap |
| S30 | 1 | 1 | 2/2 | - |
| B13 | 1 | 1 | 2/2 | - |
| B14 | 1 | 1 | 2/2 | - |
| B15 | 1 | 1 | 1/2 | ping |

Keys: **8 of 8** (predicted 8/8). Prompts: **12 of 17** (predicted >= 80 %).

Windows noise removed: storedesktopextension.exe x1.
Runs with a non-zero exit code: none.
Processes other than notepad/calc seen (not removed as noise; check by eye): none.

# Builds compared: results identical between -O0 and -O2?

| Program | strategy | behaviours -O0 | behaviours -O2 |
|---|---|---|---|
| S27 | v2 | file_write:status.txt, process:calc.exe, process:notepad.exe | - |
| S27 | v4 | file_write:status.txt, process:calc.exe, process:notepad.exe | - |
| S27 | v6 | file_write:status.txt, process:calc.exe, process:notepad.exe | - |

Identical in **61 of 64** (program, strategy) cells. Differences can come from the learners generating different replies from each build's static output (fewer replies at `-O2`), not from the programs.

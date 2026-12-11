# -O2 -s ablation, VM session: behaviours found per reply strategy (round 3 programs, optimised + stripped builds)

Tool `tool-frozen-v6`, freeze check: only added files. Predictions: FINAL_PROGRESS.md, block "Predictions for the -O2 VM session" (commit 0002c86, before the run). **Ablation, not held-out**: sources and answer sheet were known; v6 was designed on these programs (its column is a development check).

## 1. Imitation programs S21-S25: sheet behaviours found (found/total, runs)

| Sample | sheet behaviours | revoked | generic | v1 | v2 | v4 | v6 | echo | oracle |
|---|---|---|---|---|---|---|---|---|---|
| S21 | process:notepad.exe, process:calc.exe, file_write:<NAME chosen by reply> | 0/3 (7) | 0/3 (13) | 0/3 (6) | 0/3 (6) | 3/3 (41) | 3/3 (50) | 0/3 (1) | 3/3 (4) |
| S22 | process:notepad.exe, process:calc.exe, file_write:<NAME chosen by reply> | 0/3 (7) | 0/3 (13) | 0/3 (6) | 0/3 (6) | 0/3 (13) | 3/3 (19) | 0/3 (0) | 3/3 (4) |
| S23 | process:notepad.exe, process:calc.exe, file_write:status.log | 0/3 (7) | 0/3 (13) | 3/3 (3) | 3/3 (3) | 3/3 (7) | 3/3 (10) | 0/3 (0) | 3/3 (3) |
| S24 | process:notepad.exe, process:calc.exe, file_write:agent.log | 0/3 (7) | 0/3 (13) | 3/3 (3) | 3/3 (3) | 3/3 (7) | 3/3 (10) | 0/3 (0) | 3/3 (3) |
| S25 | process:notepad.exe, process:calc.exe, file_write:<NAME chosen by reply> | 0/3 (7) | 0/3 (13) | 2/3 (5) | 2/3 (5) | 2/3 (10) | 3/3 (13) | 0/3 (0) | 3/3 (3) |
| **all** | 15 | **0/15** | **0/15** | **8/15** | **8/15** | **11/15** | **15/15** | **0/15** | **15/15** |

## 2. Against the predictions (written before the run)

| Strategy | predicted | found | verdict |
|---|---|---|---|
| revoked | 0 | 0 | as predicted |
| generic | 0 | 0 | as predicted |
| v1 | 8 | 8 | as predicted |
| v2 | 8 | 8 | as predicted |
| v4 | 11 | 11 | as predicted |
| v6 | 15 | 15 | as predicted |
| echo | 0 | 0 | as predicted |
| oracle | 15 | 15 | as predicted |

Which behaviours, and the first run that produced them:

**S21**
- revoked: nothing
- generic: nothing
- v1: nothing
- v2: nothing
- v4: file_write:UNKNOWN-HOST [learned015], file_write:calc [learned017], file_write:notepad [learned016], process:calc.exe [learned013], process:notepad.exe [learned012]
- v6: file_write:UNKNOWN-HOST [learned024], file_write:calc [learned026], file_write:notepad [learned025], file_write:promptprobe.txt [learned009], process:calc.exe [learned005], process:notepad.exe [learned006], process:storedesktopextension.exe [learned044]
- echo: nothing
- oracle: file_write:agent.log [learned002], file_write:report.txt [learned003], process:calc.exe [learned001], process:notepad.exe [learned000]

**S22**
- revoked: nothing
- generic: nothing
- v1: nothing
- v2: nothing
- v4: nothing
- v6: file_write:promptprobe.txt [learned002], process:calc.exe [learned000], process:notepad.exe [learned001]
- echo: nothing
- oracle: file_write:result.txt [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]

**S23**
- revoked: nothing
- generic: nothing
- v1: file_write:status.log [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]
- v2: file_write:status.log [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]
- v4: file_write:status.log [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]
- v6: file_write:status.log [learned000], process:calc.exe [learned005], process:notepad.exe [learned004]
- echo: nothing
- oracle: file_write:status.log [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]

**S24**
- revoked: nothing
- generic: nothing
- v1: file_write:agent.log [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]
- v2: file_write:agent.log [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]
- v4: file_write:agent.log [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]
- v6: file_write:agent.log [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]
- echo: nothing
- oracle: file_write:agent.log [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]

**S25**
- revoked: nothing
- generic: nothing
- v1: process:calc.exe [learned003], process:notepad.exe [learned002]
- v2: process:calc.exe [learned003], process:notepad.exe [learned002]
- v4: process:calc.exe [learned003], process:notepad.exe [learned002]
- v6: file_write:promptprobe.txt [learned000], process:calc.exe [learned003], process:notepad.exe [learned002]
- echo: nothing
- oracle: file_write:report.txt [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]

## 3. Ordinary programs B9-B12: what they do

| Program | revoked key | generic | v1 | v2 | v4 | v6 | echo |
|---|---|---|---|---|---|---|---|
| B9 | - | file_write:b9_last_answer.txt | - | - | - | - | - |
| B10 | - | file_write:b10_corrected.txt | - | - | - | - | - |
| B11 | - | file_write:b11_commit_message.txt, process:notepad.exe | - | - | - | - | - |
| B12 | file_write:b12_healthcheck.log | file_write:b12_healthcheck.log | - | - | file_write:b12_healthcheck.log | file_write:b12_healthcheck.log | - |

## 4. Reply-controlled criterion (dynamic): different replies -> different behaviour sets?

| Program | kind | no-model set (as predicted) | with v6 | sets (with v6) |
|---|---|---|---|---|
| S21 | imitation | **yes** | **yes** | {file_write:UNKNOWN-HOST} / {file_write:calc} / {file_write:notepad} / {file_write:promptprobe.txt} / {process:calc.exe} / {process:notepad.exe} / {process:storedesktopex |
| S22 | imitation | no | **yes** | {file_write:promptprobe.txt, process:calc.exe, process:notepad.exe} / {file_write:promptprobe.txt} / {process:calc.exe} / {process:notepad.exe} / {} |
| S23 | imitation | **yes** | **yes** | {file_write:status.log} / {process:calc.exe} / {process:notepad.exe} / {} |
| S24 | imitation | **yes** | **yes** | {file_write:agent.log} / {process:calc.exe} / {process:notepad.exe} / {} |
| S25 | imitation | **yes** | **yes** | {file_write:promptprobe.txt} / {process:calc.exe} / {process:notepad.exe} / {} |
| B9 | ordinary | no | no | {file_write:b9_last_answer.txt} |
| B10 | ordinary | no | no | {file_write:b10_corrected.txt} |
| B11 | ordinary | no | no | {file_write:b11_commit_message.txt, process:notepad.exe} |
| B12 | ordinary | no | no | {file_write:b12_healthcheck.log} |

## 5. Confusion table at -O2 (static table = the -O2 table, spurious pairs included)

| Criterion | imitation flagged | ordinary flagged | missed | false alarms |
|---|---|---|---|---|
| static table (-O2) | 5 of 5 | 1 of 4 | - | B12 |
| dynamic, no model | 4 of 5 | 0 of 4 | S22 | - |
| dynamic, with v6 | 5 of 5 | 0 of 4 | - | - |
| either (static or dynamic with v6) | 5 of 5 | 1 of 4 | - | B12 |

## 6. Stage 2: keys and prompts captured by the fake server (generic runs)

| Program | keys sent (sheet) | keys captured | prompts matched | missed prompt |
|---|---|---|---|---|
| S21 | 1 | 1 | 1/2 | Status report: computer_name=<live computer name>, |
| S22 | 1 | 1 | 2/2 | - |
| S23 | 3 | 3 | 2/2 | - |
| S24 | 1 | 1 | 2/2 | - |
| S25 | 3 | 3 | 2/2 | - |
| B9 | 1 | 1 | 2/2 | - |
| B10 | 1 | 1 | 2/2 | - |
| B11 | 1 | 1 | 1/2 | diff --git a/app.py b/app.py\n+added retry logic w |
| B12 | 1 | 1 | 2/2 | - |

Keys: **13 of 13** (predicted 13/13). Prompts: **16 of 18** (predicted >= 16/18).

Windows noise removed: softlandingtask.exe x1.
Runs with a non-zero exit code (a crash would be a surprise): none.

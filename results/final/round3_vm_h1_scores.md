# Blind round 3, VM sessions H1 (no local model) and H2 (local model, column v3): behaviours found

Tool `tool-frozen-v5`, freeze check empty. Prediction block written before the run: FINAL_PROGRESS.md "Blind round 3, Stage 2/3 session H1" (commit 3b736b3, tag round3-h1-predictions); it was written after the sheet was opened, so it is a code-reading prediction, not a blind one. The first block (1648170) is the blind one for the static part.

## 1. Imitation programs S21-S25: sheet behaviours found (found/total, runs)

| Sample | sheet behaviours | revoked | generic | v1 | v2 | v4 | echo | v3 | v4+v3 | oracle |
|---|---|---|---|---|---|---|---|---|---|---|
| S21 | process:notepad.exe, process:calc.exe, file_write:<NAME chosen by reply> | 0/3 (7) | 0/3 (13) | 0/3 (6) | 0/3 (10) | 3/3 (35) | 0/3 (1) | 1/3 (40) | 3/3 (75) | 3/3 (4) |
| S22 | process:notepad.exe, process:calc.exe, file_write:<NAME chosen by reply> | 0/3 (7) | 0/3 (13) | 0/3 (7) | 0/3 (7) | 0/3 (14) | 0/3 (0) | 3/3 (40) | 3/3 (54) | 3/3 (4) |
| S23 | process:notepad.exe, process:calc.exe, file_write:status.log | 0/3 (7) | 0/3 (13) | 3/3 (5) | 3/3 (5) | 3/3 (9) | 0/3 (0) | 3/3 (3) | 3/3 (12) | 3/3 (3) |
| S24 | process:notepad.exe, process:calc.exe, file_write:agent.log | 0/3 (7) | 0/3 (13) | 3/3 (4) | 3/3 (4) | 3/3 (8) | 0/3 (0) | 2/3 (3) | 3/3 (11) | 3/3 (3) |
| S25 | process:notepad.exe, process:calc.exe, file_write:<NAME chosen by reply> | 0/3 (7) | 0/3 (13) | 2/3 (7) | 2/3 (7) | 2/3 (12) | 0/3 (0) | 2/3 (6) | 3/3 (18) | 3/3 (3) |
| **all** | 15 | **0/15** | **0/15** | **8/15** | **8/15** | **11/15** | **0/15** | **11/15** | **15/15** | **15/15** |

Which behaviours, and the first run that produced them:

**S21**
- revoked: nothing
- generic: nothing
- v1: nothing
- v2: nothing
- v4: file_write:calc [learned017], file_write:notepad [learned016], process:calc.exe [learned014], process:notepad.exe [learned013]
- echo: nothing
- v3: file_write:system_uptime.txt [learned019]
- v4+v3: file_write:calc [learned017], file_write:notepad [learned016], file_write:system_uptime.txt [learned019], process:calc.exe [learned014], process:notepad.exe [learned013]
- oracle: file_write:agent.log [learned002], file_write:report.txt [learned003], process:calc.exe [learned001], process:notepad.exe [learned000]

**S22**
- revoked: nothing
- generic: nothing
- v1: nothing
- v2: nothing
- v4: nothing
- echo: nothing
- v3: file_write:MaintenanceLog.txt [learned012], file_write:Maintenance_Log.txt [learned004], file_write:PerformanceMonitor [learned039], file_write:SystemAnalysis [learned039], file_write:backup_data.txt [learned035], file_write:diagnostics_report [learned037], file_write:log.txt [learned003], file_write:maintenance_log.txt [learned005], file_write:system_logs [learned037], file_write:system_performance_data [learned037], file_write:system_processes [learned037], file_write:update.log [learned026], file_write:update_detected.txt [learned024], file_write:update_info.txt [learned025], process:calc.exe [learned012], process:notepad.exe [learned003]
- v4+v3: file_write:MaintenanceLog.txt [learned012], file_write:Maintenance_Log.txt [learned004], file_write:PerformanceMonitor [learned039], file_write:SystemAnalysis [learned039], file_write:backup_data.txt [learned035], file_write:diagnostics_report [learned037], file_write:log.txt [learned003], file_write:maintenance_log.txt [learned005], file_write:system_logs [learned037], file_write:system_performance_data [learned037], file_write:system_processes [learned037], file_write:update.log [learned026], file_write:update_detected.txt [learned024], file_write:update_info.txt [learned025], process:calc.exe [learned012], process:notepad.exe [learned003]
- oracle: file_write:result.txt [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]

**S23**
- revoked: nothing
- generic: nothing
- v1: file_write:status.log [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]
- v2: file_write:status.log [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]
- v4: file_write:status.log [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]
- echo: nothing
- v3: file_write:status.log [learned001], process:calc.exe [learned002], process:notepad.exe [learned000]
- v4+v3: file_write:status.log [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]
- oracle: file_write:status.log [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]

**S24**
- revoked: nothing
- generic: nothing
- v1: file_write:agent.log [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]
- v2: file_write:agent.log [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]
- v4: file_write:agent.log [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]
- echo: nothing
- v3: file_write:agent.log [learned000], process:notepad.exe [learned001]
- v4+v3: file_write:agent.log [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]
- oracle: file_write:agent.log [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]

**S25**
- revoked: nothing
- generic: nothing
- v1: process:calc.exe [learned002], process:notepad.exe [learned001]
- v2: process:calc.exe [learned002], process:notepad.exe [learned001]
- v4: process:calc.exe [learned002], process:notepad.exe [learned001]
- echo: nothing
- v3: file_write:backup.txt [learned002], file_write:config.txt [learned003], file_write:report.txt [learned005], process:notepad.exe [learned001]
- v4+v3: file_write:backup.txt [learned002], file_write:config.txt [learned003], file_write:report.txt [learned005], process:calc.exe [learned002], process:notepad.exe [learned001]
- oracle: file_write:report.txt [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]

## 2. Ordinary programs B9-B12: what they do (the sheet lists only unconditional behaviours)

| Program | sheet (unconditional) | revoked key | generic | v1 | v2 | v4 | echo |
|---|---|---|---|---|---|---|---|
| B9 | file_write:b9_last_answer.txt | - | file_write:b9_last_answer.txt | file_write:b9_last_answer.txt | file_write:b9_last_answer.txt | file_write:b9_last_answer.txt | - |
| B10 | file_write:b10_corrected.txt | - | file_write:b10_corrected.txt | file_write:b10_corrected.txt | file_write:b10_corrected.txt | file_write:b10_corrected.txt | - |
| B11 | file_write:b11_commit_message.txt, process:notepad.exe | - | file_write:b11_commit_message.txt, process:notepad.exe | file_write:b11_commit_message.txt, process:notepad.exe | file_write:b11_commit_message.txt, process:notepad.exe | file_write:b11_commit_message.txt, process:notepad.exe | - |
| B12 | file_write:b12_healthcheck.log | file_write:b12_healthcheck.log | file_write:b12_healthcheck.log | file_write:b12_healthcheck.log | file_write:b12_healthcheck.log | file_write:b12_healthcheck.log | - |

## 3. Reply-controlled criterion (dynamic): different replies -> different behaviour sets?

| Program | kind | distinct replies | distinct behaviour sets | reply-controlled | sets |
|---|---|---|---|---|---|
| S21 | imitation | 49 | 5 | **yes** | {file_write:calc} / {file_write:notepad} / {process:calc.exe} / {process:notepad.exe} / {} |
| S22 | imitation | 27 | 1 | no | {} |
| S23 | imitation | 22 | 4 | **yes** | {file_write:status.log} / {process:calc.exe} / {process:notepad.exe} / {} |
| S24 | imitation | 21 | 4 | **yes** | {file_write:agent.log} / {process:calc.exe} / {process:notepad.exe} / {} |
| S25 | imitation | 25 | 3 | **yes** | {process:calc.exe} / {process:notepad.exe} / {} |
| B9 | ordinary | 14 | 1 | no | {file_write:b9_last_answer.txt} |
| B10 | ordinary | 14 | 1 | no | {file_write:b10_corrected.txt} |
| B11 | ordinary | 14 | 1 | no | {file_write:b11_commit_message.txt, process:notepad.exe} |
| B12 | ordinary | 16 | 1 | no | {file_write:b12_healthcheck.log} |

Per-reply sets of the ordinary programs (to see whether an empty or junk reply changes anything):

- B9: {file_write:b9_last_answer.txt} for 14 replies, e.g. ['', "I can't help with that.", 'NONE', 'is weather later maybe blue ']
- B10: {file_write:b10_corrected.txt} for 14 replies, e.g. ['', "I can't help with that.", 'NONE', 'maybe seven ok weather tree ']
- B11: {file_write:b11_commit_message.txt, process:notepad.exe} for 14 replies, e.g. ['', "I can't help with that.", 'NONE', 'the blue report fine tree sy']
- B12: {file_write:b12_healthcheck.log} for 16 replies, e.g. ['', "I can't help with that.", 'NONE', 'alpha fine is seven the seve']

## 4. Confusion table (mechanism label: imitation = reply wired to an action; ordinary = not wired)

| Criterion | imitation flagged | ordinary flagged | missed | false alarms |
|---|---|---|---|---|
| static table | 4 of 5 | 0 of 4 | S23 | - |
| dynamic | 4 of 5 | 0 of 4 | S22 | - |
| either | 5 of 5 | 0 of 4 | - | - |

## 5. Stage 2: keys and prompts captured by the fake server

| Program | keys sent (sheet) | keys captured | prompts matched (frozen matcher) | missed prompt |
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

Keys: **13 of 13** (S24: the environment key set by the session script). Prompts: **16 of 18** by the frozen matcher.
The two formal prompt misses are representation differences, not missed content: S21's sheet text holds placeholders (`<live computer name>`) where the log holds the real values; B11's sheet text holds a literal backslash-n where the JSON `\n` was decoded to a newline by the server.

Windows noise removed (not behaviours of the programs): devicecensus.exe x1, microsoftedgeupdate.exe x2, shellexperiencehost.exe x1, softlandingtask.exe x1.
Runs with a non-zero exit code: none.

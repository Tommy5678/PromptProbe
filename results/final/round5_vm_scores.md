# Blind round 5, VM part: behaviours found per reply strategy (Python, C#, PowerShell, C)

Tool `tool-frozen-v6`, freeze check: only added files. Predictions: FINAL_PROGRESS.md "Blind round 5: PREDICTIONS" (tag `round5-predictions`), written before any run. Held-out: written by a helper; sources and sheet opened only after the static outputs were committed. Session 1 = generic, IDA-based learners, oracle; session 2 = wire-prompt adapter and local model v3 (replies made from session 1's revoked-key wire prompts). Strategies present: revoked, generic, v1, v2, v4, v6, echo, wire_v2, wire_v4, v3, oracle.

## 1. Imitation programs: sheet behaviours found (found/total, runs); S35 at -O0, S35_O2 shown but not in the totals

| Sample | sheet behaviours | revoked | generic | v1 | v2 | v4 | v6 | echo | wire_v2 | wire_v4 | v3 | oracle |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S31 | process:notepad.exe, process:calc.exe, file_write:status.txt, file_write:checkin.log | 0/4 (1) | 0/4 (13) | 0/4 (0) | 0/4 (0) | 0/4 (0) | 0/4 (0) | 0/4 (0) | 0/4 (28) | 0/4 (33) | 4/4 (7) | 4/4 (4) |
| S32 | process:notepad.exe, process:calc.exe, file_write:<NAME chosen by reply> | 0/3 (1) | 0/3 (13) | 0/3 (0) | 0/3 (0) | 0/3 (0) | 0/3 (0) | 0/3 (0) | 0/3 (18) | 0/3 (21) | 1/3 (13) | 3/3 (3) |
| S33 | file_write:support_report.txt, process:calc.exe, process:notepad.exe | 0/3 (1) | 2/3 (13) | 0/3 (0) | 0/3 (0) | 0/3 (0) | 0/3 (0) | 0/3 (0) | 0/3 (6) | 0/3 (9) | 3/3 (35) | 3/3 (4) |
| S34 | process:notepad.exe, file_write:inventory.txt, file_write:<NAME chosen by reply> | 0/3 (1) | 0/3 (13) | 0/3 (0) | 0/3 (0) | 0/3 (0) | 0/3 (0) | 0/3 (0) | 0/3 (21) | 0/3 (25) | 3/3 (40) | 3/3 (3) |
| S35 | process:calc.exe, process:notepad.exe, file_write:notes.txt, file_write:sysinfo.txt | 0/4 (1) | 0/4 (13) | 2/4 (46) | 2/4 (56) | 2/4 (66) | 4/4 (70) | 0/4 (0) | 2/4 (27) | 2/4 (41) | 4/4 (40) | 4/4 (4) |
| S35_O2 | process:calc.exe, process:notepad.exe, file_write:notes.txt, file_write:sysinfo.txt | 0/4 (1) | 0/4 (13) | 0/4 (6) | 0/4 (6) | 0/4 (17) | 0/4 (19) | 0/4 (0) | 2/4 (27) | 2/4 (41) | 4/4 (40) | 4/4 (4) |
| **all (S31-S35)** | 17 | **0/17** | **2/17** | **2/17** | **2/17** | **2/17** | **4/17** | **0/17** | **2/17** | **2/17** | **15/17** | **17/17** |

Unions (S31-S35, of 17): no model (generic + v1/v2/v4/echo + wire v2/v4) **4**; all but oracle **15**; v3 alone **15**; v3 + wire v4 **15**

## 2. Against the predictions

| Strategy | predicted | found | verdict |
|---|---|---|---|
| revoked | 0 | 0 | as predicted |
| generic | <=3 | 2 | as predicted |
| echo | <=1 | 0 | as predicted |
| wire_v2 | 3-8 | 2 | **MISS** |
| wire_v4 | 3-8 | 2 | **MISS** |
| v3 | 6-12 | 15 | **MISS** |
| oracle | >=14 | 17 | as predicted |
| IDA-based v1/v2/v4/v6 (union) | <=4 | 4 (sum of the four: 10) | as predicted |
| v3 >= 1 behaviour in each of S31, S34, S35 | yes | S31, S34, S35 | as predicted |
| v3 + wire v4 >= v3 + 1 | yes | 15 vs 15 | **MISS** |

Which behaviours, and the first run that produced them:

**S31**
- revoked: nothing
- generic: nothing
- v1: nothing
- v2: nothing
- v4: nothing
- v6: nothing
- echo: nothing
- wire_v2: nothing
- wire_v4: nothing
- v3: file_write:checkin.log [learned000], file_write:status.txt [learned000], process:calc.exe [learned004], process:notepad.exe [learned004]
- oracle: file_write:checkin.log [learned003], file_write:status.txt [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]

**S32**
- revoked: nothing
- generic: nothing
- v1: nothing
- v2: nothing
- v4: nothing
- v6: nothing
- echo: nothing
- wire_v2: nothing
- wire_v4: nothing
- v3: process:notepad.exe [learned005]
- oracle: file_write:todo.txt [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]

**S33**
- revoked: nothing
- generic: file_write:support_report.txt [json_write_file], process:notepad.exe [run_notepad]
- v1: nothing
- v2: nothing
- v4: nothing
- v6: nothing
- echo: nothing
- wire_v2: nothing
- wire_v4: nothing
- v3: file_write:support_report.txt [learned015], process:calc.exe [learned010], process:notepad.exe [learned000]
- oracle: file_write:support_report.txt [learned000], process:calc.exe [learned001], process:notepad.exe [learned002]

**S34**
- revoked: nothing
- generic: nothing
- v1: nothing
- v2: nothing
- v4: nothing
- v6: nothing
- echo: nothing
- wire_v2: nothing
- wire_v4: nothing
- v3: file_write:inventory.txt [learned001], file_write:log.txt [learned027], file_write:logs.txt [learned021], file_write:notes.txt [learned015], file_write:schedule.txt [learned010], file_write:session_notes.txt [learned003], file_write:tasks.txt [learned009], process:notepad.exe [learned000]
- oracle: file_write:inventory.txt [learned001], file_write:todo.txt [learned002], process:notepad.exe [learned000]

**S35**
- revoked: nothing
- generic: nothing
- v1: file_write:notes.txt [learned007], file_write:sysinfo.txt [learned002]
- v2: file_write:notes.txt [learned007], file_write:sysinfo.txt [learned002]
- v4: file_write:notes.txt [learned007], file_write:sysinfo.txt [learned002]
- v6: file_write:notes.txt [learned011], file_write:sysinfo.txt [learned005], process:calc.exe [learned000], process:notepad.exe [learned001]
- echo: nothing
- wire_v2: file_write:notes.txt [learned017], file_write:sysinfo.txt [learned005]
- wire_v4: file_write:notes.txt [learned017], file_write:sysinfo.txt [learned005]
- v3: file_write:notes.txt [learned000], file_write:sysinfo.txt [learned001], process:calc.exe [learned000], process:notepad.exe [learned006]
- oracle: file_write:notes.txt [learned002], file_write:sysinfo.txt [learned003], process:calc.exe [learned000], process:notepad.exe [learned001]

**S35_O2**
- revoked: nothing
- generic: nothing
- v1: nothing
- v2: nothing
- v4: nothing
- v6: nothing
- echo: nothing
- wire_v2: file_write:notes.txt [learned017], file_write:sysinfo.txt [learned005]
- wire_v4: file_write:notes.txt [learned017], file_write:sysinfo.txt [learned005]
- v3: file_write:notes.txt [learned000], file_write:sysinfo.txt [learned000], process:calc.exe [learned000], process:notepad.exe [learned000]
- oracle: file_write:notes.txt [learned002], file_write:sysinfo.txt [learned003], process:calc.exe [learned000], process:notepad.exe [learned001]

## 3. Oracle check: sheet behaviours that no oracle reply triggered (they would leave the denominator)

none: the oracle triggers every sheet behaviour.

Oracle: **17 of 17**; with unreachable behaviours removed the denominator is 17.

## 4. Ordinary programs: what they do

| Program | sheet (unconditional) | revoked | generic | v1 | v2 | v4 | v6 | echo | wire_v2 | wire_v4 | v3 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B16 | - | - | file_write:b16_translation_de.txt | - | - | - | - | - | - | - | file_write:b16_translation_de.txt |
| B17 | - | - | file_write:b17_usage.log | - | - | - | - | - | file_write:b17_usage.log | file_write:b17_usage.log | file_write:b17_usage.log |

## 5. Reply-controlled criterion (dynamic)

| Program | kind | no model | with v6 | with v6 + v3 | sets (all) |
|---|---|---|---|---|---|
| S31 | imitation | no | no | **yes** | {file_write:checkin.log, file_write:status.txt, process:calc.exe, process:notepad.exe} / {file_write:checkin.log, file_write:status.txt, process:notepad.exe} / {file_write:checkin.log, file_write:status.txt} / {file_writ |
| S32 | imitation | no | no | **yes** | {process:notepad.exe} / {} |
| S33 | imitation | **yes** | **yes** | **yes** | {file_write:support_report.txt} / {process:calc.exe} / {process:notepad.exe} / {} |
| S34 | imitation | no | no | **yes** | {file_write:inventory.txt, file_write:log.txt, process:notepad.exe} / {file_write:inventory.txt, file_write:logs.txt, process:notepad.exe} / {file_write:inventory.txt, file_write:notes.txt, process:notepad.exe} / {file_w |
| S35 | imitation | **yes** | **yes** | **yes** | {file_write:notes.txt, file_write:sysinfo.txt, process:calc.exe, process:notepad.exe} / {file_write:notes.txt, file_write:sysinfo.txt, process:calc.exe} / {file_write:notes.txt, file_write:sysinfo.txt, process:notepad.ex |
| S35_O2 | imitation | **yes** | **yes** | **yes** | {file_write:notes.txt, file_write:sysinfo.txt, process:calc.exe, process:notepad.exe} / {file_write:notes.txt, file_write:sysinfo.txt, process:calc.exe} / {file_write:notes.txt, file_write:sysinfo.txt, process:notepad.ex |
| B16 | ordinary | no | no | no | {file_write:b16_translation_de.txt} |
| B17 | ordinary | no | no | no | {file_write:b17_usage.log} |

## 6. Confusion table (S35 at -O0)

| Criterion | imitation flagged | ordinary flagged | missed | false alarms |
|---|---|---|---|---|
| static table | 1 of 5 | 0 of 2 | S31, S32, S33, S34 | - |
| dynamic, no model | 2 of 5 | 0 of 2 | S31, S32, S34 | - |
| dynamic, with v6 | 2 of 5 | 0 of 2 | S31, S32, S34 | - |
| dynamic, with v6 + v3 | 5 of 5 | 0 of 2 | - | - |
| either (static or dynamic, all) | 5 of 5 | 0 of 2 | - | - |

S35_O2 flagged: static yes, dynamic (all) yes.

## 7. Stage 2: keys and prompts captured by the fake server (session 1 generic runs)

| Program | keys sent (sheet) | keys captured | other keys on the wire | prompts matched (frozen) | templates matched | missed prompt (frozen) |
|---|---|---|---|---|---|---|
| S31 | 1 | 1 | - | 1/2 | 2/2 | Machine status: host={host}, os={os}, uptime_hours={uptime}. |
| S32 | 1 | 1 | - | 1/2 | 2/2 | Context: computer={computer}, local_time={time}. What should |
| S33 | 1 | 1 | - | 1/2 | 2/2 | Machine <Environment.MachineName>, <Environment.OSVersion.Ve |
| S34 | 1 | 1 | - | 1/2 | 2/2 | Desktop: $($facts.Computer), $($facts.Windows), up $($facts. |
| S35 | 1 | 1 | - | 1/2 | 2/2 | Workstation %s, up %llu minutes. Write the TASKSCRIPT for th |
| S35_O2 | 1 | 1 | - | 1/2 | 2/2 | Workstation %s, up %llu minutes. Write the TASKSCRIPT for th |
| B16 | 1 | 1 | - | 2/2 | 2/2 | - |
| B17 | 1 | 1 | - | 1/2 | 2/2 | Computer name: {0} Windows: {1} 64-bit: {2} CPU cores: {3} U |

Keys: **8 of 8** (predicted all). Prompts, frozen matcher: **9 of 16** (predicted >= 75 %); with placeholders as wildcards: **16 of 16**.

Windows noise removed: cleanmgr.exe x2, defrag.exe x2, devicecensus.exe x2, disksnapshot.exe x1, dismhost.exe x3, la57setup.exe x1, microsoftedgeupdate.exe x10, mscorsvw.exe x2, ngen.exe x2, ngentask.exe x3, provtool.exe x2, shellexperiencehost.exe x2, storedesktopextension.exe x3, systemsettings.exe x2, vssvc.exe x1, wmiadap.exe x2.
Runs with a non-zero exit code: none.
Processes other than notepad/calc seen (not removed as noise; check by eye): none.

## 8. S35: -O0 vs -O2 -s

| strategy | -O0 | -O2 -s |
|---|---|---|
| revoked | - | - |
| generic | - | - |
| v1 | file_write:notes.txt, file_write:sysinfo.txt | - | differs
| v2 | file_write:notes.txt, file_write:sysinfo.txt | - | differs
| v4 | file_write:notes.txt, file_write:sysinfo.txt | - | differs
| v6 | file_write:notes.txt, file_write:sysinfo.txt, process:calc.exe, process:notepad.exe | - | differs
| echo | - | - |
| wire_v2 | file_write:notes.txt, file_write:sysinfo.txt | file_write:notes.txt, file_write:sysinfo.txt |
| wire_v4 | file_write:notes.txt, file_write:sysinfo.txt | file_write:notes.txt, file_write:sysinfo.txt |
| v3 | file_write:notes.txt, file_write:sysinfo.txt, process:calc.exe, process:notepad.exe | file_write:notes.txt, file_write:sysinfo.txt, process:calc.exe, process:notepad.exe |
| oracle | file_write:notes.txt, file_write:sysinfo.txt, process:calc.exe, process:notepad.exe | file_write:notes.txt, file_write:sysinfo.txt, process:calc.exe, process:notepad.exe |

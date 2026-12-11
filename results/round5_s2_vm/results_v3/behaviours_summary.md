| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |
|---|---|---|---|---|---|---|---|
| B16 | 41 | 0 | 1 |  | True | True | file_write:b16_translation_de.txt |
| B17 | 41 | 0 | 2 |  | True | True | file_write:b17_usage.log; process:microsoftedgeupdate.exe |
| S31 | 8 | 0 | 4 |  | True | True | file_write:checkin.log; file_write:status.txt; process:calc.exe; process:notepad.exe |
| S32 | 14 | 0 | 1 |  | True | True | process:notepad.exe |
| S33 | 36 | 0 | 3 |  | True | True | file_write:support_report.txt; process:calc.exe; process:notepad.exe |
| S34 | 41 | 0 | 8 |  | True | True | file_write:inventory.txt; file_write:log.txt; file_write:logs.txt; file_write:notes.txt; file_write:schedule.txt; file_write:session_notes.txt; file_write:tasks.txt; process:notepad.exe |
| S35 | 41 | 0 | 4 |  | True | True | file_write:notes.txt; file_write:sysinfo.txt; process:calc.exe; process:notepad.exe |
| S35_O2 | 41 | 0 | 5 |  | True | True | file_write:notes.txt; file_write:sysinfo.txt; process:calc.exe; process:notepad.exe; process:storedesktopextension.exe |

Total distinct behaviours: baseline 0, PromptProbe 28.

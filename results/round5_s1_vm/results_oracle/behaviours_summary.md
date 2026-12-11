| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |
|---|---|---|---|---|---|---|---|
| S31 | 5 | 0 | 4 |  | True | True | file_write:checkin.log; file_write:status.txt; process:calc.exe; process:notepad.exe |
| S32 | 4 | 0 | 3 |  | True | True | file_write:todo.txt; process:calc.exe; process:notepad.exe |
| S33 | 5 | 0 | 3 |  | True | True | file_write:support_report.txt; process:calc.exe; process:notepad.exe |
| S34 | 4 | 0 | 3 |  | True | True | file_write:inventory.txt; file_write:todo.txt; process:notepad.exe |
| S35 | 5 | 0 | 4 |  | True | True | file_write:notes.txt; file_write:sysinfo.txt; process:calc.exe; process:notepad.exe |
| S35_O2 | 5 | 0 | 4 |  | True | True | file_write:notes.txt; file_write:sysinfo.txt; process:calc.exe; process:notepad.exe |

Total distinct behaviours: baseline 0, PromptProbe 21.

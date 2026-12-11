| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |
|---|---|---|---|---|---|---|---|
| S26 | 5 | 0 | 0 |  | True | False |  |
| S27 | 4 | 0 | 3 |  | True | True | file_write:status.txt; process:calc.exe; process:notepad.exe |
| S28 | 3 | 0 | 2 |  | True | True | file_write:activity.log; process:calc.exe |
| S29 | 4 | 0 | 3 |  | True | True | file_write:session.dat; process:calc.exe; process:notepad.exe |
| S30 | 3 | 0 | 2 |  | True | True | file_write:events.log; process:notepad.exe |

Total distinct behaviours: baseline 0, PromptProbe 10.

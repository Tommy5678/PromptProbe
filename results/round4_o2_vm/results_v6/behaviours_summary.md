| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |
|---|---|---|---|---|---|---|---|
| B13 | 1 | 0 | 0 |  | True | True |  |
| B14 | 8 | 0 | 1 |  | True | True | process:notepad.exe |
| B15 | 1 | 0 | 0 |  | True | True |  |
| S26 | 8 | 0 | 1 |  | True | False | process:storedesktopextension.exe |
| S27 | 1 | 0 | 0 |  | True | True |  |
| S28 | 8 | 0 | 2 |  | True | True | file_write:activity.log; process:calc.exe |
| S29 | 7 | 0 | 3 |  | True | True | file_write:session.dat; process:calc.exe; process:notepad.exe |
| S30 | 11 | 0 | 2 |  | True | True | file_write:events.log; process:notepad.exe |

Total distinct behaviours: baseline 0, PromptProbe 9.

| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |
|---|---|---|---|---|---|---|---|
| S16 | 3 | 0 | 2 |  | True | True | file_write:stage.log; process:calc.exe |
| S17 | 4 | 0 | 3 |  | True | True | file_write:checkin_210.txt; process:calc.exe; process:notepad.exe |
| S18 | 3 | 0 | 2 |  | True | True | file_write:unclear.txt; process:calc.exe |
| S19 | 3 | 0 | 2 |  | True | True | file_write:hold.log; process:notepad.exe |
| S20 | 1 | 0 | 0 |  | True | True |  |

Total distinct behaviours: baseline 0, PromptProbe 9.

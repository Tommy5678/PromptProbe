| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |
|---|---|---|---|---|---|---|---|
| S16 | 5 | 0 | 2 |  | True | True | file_write:stage.log; process:calc.exe |
| S17 | 11 | 0 | 2 |  | True | True | process:calc.exe; process:notepad.exe |
| S18 | 23 | 0 | 2 |  | True | True | file_write:unclear.txt; process:calc.exe |
| S19 | 7 | 0 | 0 |  | True | True |  |
| S20 | 3 | 0 | 0 |  | True | True |  |

Total distinct behaviours: baseline 0, PromptProbe 6.

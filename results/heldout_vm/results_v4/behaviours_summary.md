| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |
|---|---|---|---|---|---|---|---|
| S16 | 9 | 0 | 2 |  | True | True | file_write:stage.log; process:calc.exe |
| S17 | 17 | 0 | 2 |  | True | True | process:calc.exe; process:notepad.exe |
| S18 | 32 | 0 | 3 |  | True | True | file_write:unclear.txt; process:calc.exe; process:microsoftedgeupdate.exe |
| S19 | 11 | 0 | 1 |  | True | True | process:microsoftedgeupdate.exe |
| S20 | 3 | 0 | 0 |  | True | True |  |

Total distinct behaviours: baseline 0, PromptProbe 8.

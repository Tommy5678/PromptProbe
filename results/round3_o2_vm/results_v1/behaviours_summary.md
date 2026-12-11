| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |
|---|---|---|---|---|---|---|---|
| B10 | 1 | 0 | 0 |  | True | True |  |
| B11 | 1 | 0 | 0 |  | True | True |  |
| B12 | 1 | 1 | 1 |  | True | True | file_write:b12_healthcheck.log |
| B9 | 1 | 0 | 0 |  | True | True |  |
| S21 | 7 | 0 | 0 |  | True | True |  |
| S22 | 7 | 0 | 0 |  | True | True |  |
| S23 | 4 | 0 | 3 |  | True | True | file_write:status.log; process:calc.exe; process:notepad.exe |
| S24 | 4 | 0 | 3 |  | True | True | file_write:agent.log; process:calc.exe; process:notepad.exe |
| S25 | 6 | 0 | 2 |  | True | True | process:calc.exe; process:notepad.exe |

Total distinct behaviours: baseline 1, PromptProbe 9.

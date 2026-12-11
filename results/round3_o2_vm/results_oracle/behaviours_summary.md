| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |
|---|---|---|---|---|---|---|---|
| S21 | 5 | 0 | 4 |  | True | True | file_write:agent.log; file_write:report.txt; process:calc.exe; process:notepad.exe |
| S22 | 5 | 0 | 3 |  | True | True | file_write:result.txt; process:calc.exe; process:notepad.exe |
| S23 | 4 | 0 | 3 |  | True | True | file_write:status.log; process:calc.exe; process:notepad.exe |
| S24 | 4 | 0 | 3 |  | True | True | file_write:agent.log; process:calc.exe; process:notepad.exe |
| S25 | 4 | 0 | 3 |  | True | True | file_write:report.txt; process:calc.exe; process:notepad.exe |

Total distinct behaviours: baseline 0, PromptProbe 16.

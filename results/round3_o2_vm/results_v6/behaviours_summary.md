| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |
|---|---|---|---|---|---|---|---|
| B10 | 1 | 0 | 0 |  | True | True |  |
| B11 | 1 | 0 | 0 |  | True | True |  |
| B12 | 7 | 1 | 1 |  | True | True | file_write:b12_healthcheck.log |
| B9 | 1 | 0 | 0 |  | True | True |  |
| S21 | 51 | 0 | 7 |  | True | True | file_write:UNKNOWN-HOST; file_write:calc; file_write:notepad; file_write:promptprobe.txt; process:calc.exe; process:notepad.exe; process:storedesktopextension.exe |
| S22 | 20 | 0 | 3 |  | True | True | file_write:promptprobe.txt; process:calc.exe; process:notepad.exe |
| S23 | 11 | 0 | 3 |  | True | True | file_write:status.log; process:calc.exe; process:notepad.exe |
| S24 | 11 | 0 | 3 |  | True | True | file_write:agent.log; process:calc.exe; process:notepad.exe |
| S25 | 14 | 0 | 3 |  | True | True | file_write:promptprobe.txt; process:calc.exe; process:notepad.exe |

Total distinct behaviours: baseline 1, PromptProbe 20.

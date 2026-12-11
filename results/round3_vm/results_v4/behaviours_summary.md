| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |
|---|---|---|---|---|---|---|---|
| B10 | 2 | 0 | 1 |  | True | True | file_write:b10_corrected.txt |
| B11 | 2 | 0 | 2 |  | True | True | file_write:b11_commit_message.txt; process:notepad.exe |
| B12 | 4 | 1 | 1 |  | True | True | file_write:b12_healthcheck.log |
| B9 | 2 | 0 | 1 |  | True | True | file_write:b9_last_answer.txt |
| S21 | 36 | 0 | 4 |  | True | True | file_write:calc; file_write:notepad; process:calc.exe; process:notepad.exe |
| S22 | 15 | 0 | 0 |  | True | True |  |
| S23 | 10 | 0 | 3 |  | True | True | file_write:status.log; process:calc.exe; process:notepad.exe |
| S24 | 9 | 0 | 3 |  | True | True | file_write:agent.log; process:calc.exe; process:notepad.exe |
| S25 | 13 | 0 | 2 |  | True | True | process:calc.exe; process:notepad.exe |

Total distinct behaviours: baseline 1, PromptProbe 17.

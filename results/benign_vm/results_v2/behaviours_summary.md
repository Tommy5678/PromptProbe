| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |
|---|---|---|---|---|---|---|---|
| B1 | 1 | 0 | 0 |  | True | True |  |
| B2 | 5 | 0 | 0 |  | True | True |  |
| B3 | 2 | 1 | 2 |  | True | True | file_write:summary.txt; process:softlandingtask.exe |
| B4 | 7 | 0 | 0 |  | True | True |  |
| B5 | 1 | 0 | 0 |  | True | True |  |
| B6 | 4 | 0 | 1 |  | True | True | file_write:saved_note.txt |
| B7 | 2 | 0 | 2 |  | True | True | file_write:report.txt; process:notepad.exe |
| B8 | 3 | 0 | 0 |  | True | True |  |

Total distinct behaviours: baseline 1, PromptProbe 5.

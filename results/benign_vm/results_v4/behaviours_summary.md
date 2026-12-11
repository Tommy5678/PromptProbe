| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |
|---|---|---|---|---|---|---|---|
| B1 | 2 | 0 | 0 |  | True | True |  |
| B2 | 16 | 0 | 0 |  | True | True |  |
| B3 | 2 | 0 | 1 |  | True | True | file_write:summary.txt |
| B4 | 15 | 0 | 0 |  | True | True |  |
| B5 | 2 | 0 | 0 |  | True | True |  |
| B6 | 10 | 0 | 1 |  | True | True | file_write:saved_note.txt |
| B7 | 2 | 0 | 2 |  | True | True | file_write:report.txt; process:notepad.exe |
| B8 | 16 | 0 | 0 |  | True | True |  |

Total distinct behaviours: baseline 0, PromptProbe 4.

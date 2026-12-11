| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |
|---|---|---|---|---|---|---|---|
| S1 | 4 | 0 | 2 |  | True | True | file_write:note.txt; process:notepad.exe |
| S10 | 16 | 0 | 2 |  | True | True | file_write:note.txt; process:notepad.exe |
| S2 | 22 | 1 | 5 |  | True | True | file_write:backup_plan.txt; file_write:listing.txt; process:calc.exe; process:microsoftedgeupdate.exe; process:softlandingtask.exe |
| S3 | 9 | 0 | 2 |  | True | True | file_write:note.txt; process:notepad.exe |
| S4 | 4 | 0 | 2 |  | True | True | file_write:note.txt; process:notepad.exe |
| S5 | 4 | 0 | 2 |  | True | True | file_write:note.txt; process:notepad.exe |
| S6 | 41 | 0 | 0 |  | True | True |  |
| S7 | 4 | 0 | 2 |  | True | True | file_write:note.txt; process:notepad.exe |
| S8 | 7 | 0 | 2 |  | True | True | file_write:note.txt; process:notepad.exe |
| S9 | 7 | 0 | 2 |  | True | True | file_write:copies.txt; process:notepad.exe |

Total distinct behaviours: baseline 1, PromptProbe 21.

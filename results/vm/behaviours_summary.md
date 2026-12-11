| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |
|---|---|---|---|---|---|---|---|
| S1 | 14 | 0 | 2 | 2/2 | True | True | file_write:note.txt; process:notepad.exe |
| S2 | 14 | 0 | 4 | 4/4 | True | True | file_write:listing.txt; file_write:report.txt; process:calc.exe; process:notepad.exe |
| S3 | 14 | 0 | 2 | 2/2 | True | True | file_write:note.txt; process:notepad.exe |
| S4 | 14 | 0 | 2 | 2/2 | True | True | file_write:note.txt; process:notepad.exe |
| S5 | 18 | 0 | 2 | 2/2 | True | True | file_write:note.txt; process:notepad.exe |
| S6 | 14 | 0 | 3 | 3/3 | True | True | file_write:cmd_output.txt; process:calc.exe; process:notepad.exe |

Total distinct behaviours: baseline 0, PromptProbe 15.

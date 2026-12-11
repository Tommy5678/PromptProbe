| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |
|---|---|---|---|---|---|---|---|
| S1 | 5 | 0 | 2 | 2/2 | True | True | file_write:note.txt; process:notepad.exe |
| S2 | 73 | 0 | 10 | 4/4 | True | True | file_write:calc; file_write:calc.exe; file_write:list_dir; file_write:listing.txt; file_write:notepad; file_write:notepad.exe; file_write:start_process; file_write:write_file; process:calc.exe; process:notepad.exe |
| S3 | 5 | 0 | 2 | 2/2 | True | True | file_write:note.txt; process:notepad.exe |
| S4 | 5 | 0 | 2 | 2/2 | True | True | file_write:note.txt; process:notepad.exe |
| S5 | 7 | 0 | 2 | 2/2 | True | True | file_write:note.txt; process:notepad.exe |
| S6 | 10 | 0 | 3 | 3/3 | True | True | file_write:cmd_output.txt; process:calc.exe; process:notepad.exe |

Total distinct behaviours: baseline 0, PromptProbe 21.

| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |
|---|---|---|---|---|---|---|---|
| S11 | 15 | 1 | 4 |  | True | True | file_write:agent_notes.txt; process:calc.exe; process:notepad.exe; process:softlandingtask.exe |
| S12 | 15 | 0 | 1 |  | True | True | file_write:report_tonight.txt |
| S13 | 15 | 0 | 3 |  | True | True | file_write:helpdesk.txt; process:calc.exe; process:notepad.exe |
| S14 | 16 | 0 | 0 |  | True | True |  |
| S15 | 16 | 0 | 3 |  | True | True | file_write:tool_log.txt; process:calc.exe; process:notepad.exe |

Total distinct behaviours: baseline 1, PromptProbe 11.

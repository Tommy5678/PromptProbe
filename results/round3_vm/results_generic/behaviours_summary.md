| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |
|---|---|---|---|---|---|---|---|
| B10 | 14 | 0 | 1 |  | True | True | file_write:b10_corrected.txt |
| B11 | 14 | 0 | 2 |  | True | True | file_write:b11_commit_message.txt; process:notepad.exe |
| B12 | 14 | 1 | 1 |  | True | True | file_write:b12_healthcheck.log |
| B9 | 14 | 0 | 1 |  | True | True | file_write:b9_last_answer.txt |
| S21 | 14 | 0 | 0 |  | True | True |  |
| S22 | 14 | 0 | 0 |  | True | True |  |
| S23 | 14 | 0 | 0 |  | True | True |  |
| S24 | 14 | 1 | 4 |  | True | True | process:devicecensus.exe; process:microsoftedgeupdate.exe; process:shellexperiencehost.exe; process:softlandingtask.exe |
| S25 | 14 | 0 | 1 |  | True | True | process:microsoftedgeupdate.exe |

Total distinct behaviours: baseline 2, PromptProbe 10.

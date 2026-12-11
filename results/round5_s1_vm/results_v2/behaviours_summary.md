| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |
|---|---|---|---|---|---|---|---|
| B16 | 1 | 0 | 0 |  | True | True |  |
| B17 | 1 | 0 | 0 |  | True | True |  |
| S31 | 1 | 0 | 0 |  | True | True |  |
| S32 | 1 | 0 | 0 |  | True | True |  |
| S33 | 1 | 0 | 0 |  | True | True |  |
| S34 | 1 | 0 | 0 |  | True | True |  |
| S35 | 57 | 0 | 8 |  | True | True | file_write:notes.txt; file_write:sysinfo.txt; process:cleanmgr.exe; process:disksnapshot.exe; process:dismhost.exe; process:mscorsvw.exe; process:ngen.exe; process:ngentask.exe |
| S35_O2 | 7 | 0 | 0 |  | True | True |  |

Total distinct behaviours: baseline 0, PromptProbe 8.

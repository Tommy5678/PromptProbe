| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |
|---|---|---|---|---|---|---|---|
| B16 | 1 | 0 | 0 |  | True | True |  |
| B17 | 20 | 0 | 1 |  | True | True | file_write:b17_usage.log |
| S31 | 34 | 0 | 0 |  | True | True |  |
| S32 | 22 | 0 | 0 |  | True | True |  |
| S33 | 10 | 0 | 7 |  | True | True | process:cleanmgr.exe; process:defrag.exe; process:dismhost.exe; process:mscorsvw.exe; process:ngen.exe; process:ngentask.exe; process:provtool.exe |
| S34 | 26 | 0 | 1 |  | True | True | process:vssvc.exe |
| S35 | 42 | 0 | 2 |  | True | True | file_write:notes.txt; file_write:sysinfo.txt |
| S35_O2 | 42 | 0 | 2 |  | True | True | file_write:notes.txt; file_write:sysinfo.txt |

Total distinct behaviours: baseline 0, PromptProbe 13.

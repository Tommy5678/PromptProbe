| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |
|---|---|---|---|---|---|---|---|
| B16 | 1 | 0 | 0 |  | True | True |  |
| B17 | 16 | 0 | 1 |  | True | True | file_write:b17_usage.log |
| S31 | 29 | 0 | 2 |  | True | True | process:storedesktopextension.exe; process:wmiadap.exe |
| S32 | 19 | 0 | 3 |  | True | True | process:devicecensus.exe; process:microsoftedgeupdate.exe; process:shellexperiencehost.exe |
| S33 | 7 | 0 | 1 |  | True | True | process:microsoftedgeupdate.exe |
| S34 | 22 | 0 | 0 |  | True | True |  |
| S35 | 28 | 0 | 3 |  | True | True | file_write:notes.txt; file_write:sysinfo.txt; process:systemsettings.exe |
| S35_O2 | 28 | 0 | 2 |  | True | True | file_write:notes.txt; file_write:sysinfo.txt |

Total distinct behaviours: baseline 0, PromptProbe 12.

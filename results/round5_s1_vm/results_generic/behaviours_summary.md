| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |
|---|---|---|---|---|---|---|---|
| B16 | 14 | 1 | 2 |  | True | True | file_write:b16_translation_de.txt; process:microsoftedgeupdate.exe |
| B17 | 14 | 0 | 2 |  | True | True | file_write:b17_usage.log; process:systemsettings.exe |
| S31 | 14 | 0 | 1 |  | True | True | process:microsoftedgeupdate.exe |
| S32 | 14 | 0 | 2 |  | True | True | process:storedesktopextension.exe; process:wmiadap.exe |
| S33 | 14 | 0 | 2 |  | True | True | file_write:support_report.txt; process:notepad.exe |
| S34 | 14 | 0 | 1 |  | True | True | process:shellexperiencehost.exe |
| S35 | 14 | 0 | 0 |  | True | True |  |
| S35_O2 | 14 | 0 | 2 |  | True | True | process:devicecensus.exe; process:microsoftedgeupdate.exe |

Total distinct behaviours: baseline 1, PromptProbe 12.

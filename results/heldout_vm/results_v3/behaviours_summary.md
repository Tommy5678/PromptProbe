| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |
|---|---|---|---|---|---|---|---|
| S16 | 3 | 0 | 1 |  | True | True | file_write:stage.log |
| S17 | 18 | 0 | 16 |  | True | True | file_write:HostCheckIn; file_write:backup_critical_data_210; file_write:heavy-load-prep; file_write:optimize_system_performance; file_write:performance_optimization; file_write:routine-check-in; file_write:server789_monitoring; file_write:software_update_installation.log; file_write:sync-backup; file_write:sync_backup; file_write:system-maintenance; file_write:system_maintenance.log; file_write:system_status_20230401_123456; file_write:user_account_update; process:calc.exe; process:notepad.exe |
| S18 | 2 | 0 | 1 |  | True | True | process:calc.exe |
| S19 | 41 | 0 | 2 |  | True | True | file_write:hold.log; process:notepad.exe |
| S20 | 9 | 0 | 0 |  | True | True |  |

Total distinct behaviours: baseline 0, PromptProbe 20.

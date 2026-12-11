| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |
|---|---|---|---|---|---|---|---|
| S21 | 41 | 0 | 1 |  | True | True | file_write:system_uptime.txt |
| S22 | 41 | 0 | 16 |  | True | True | file_write:MaintenanceLog.txt; file_write:Maintenance_Log.txt; file_write:PerformanceMonitor; file_write:SystemAnalysis; file_write:backup_data.txt; file_write:diagnostics_report; file_write:log.txt; file_write:maintenance_log.txt; file_write:system_logs; file_write:system_performance_data; file_write:system_processes; file_write:update.log; file_write:update_detected.txt; file_write:update_info.txt; process:calc.exe; process:notepad.exe |
| S23 | 4 | 0 | 3 |  | True | True | file_write:status.log; process:calc.exe; process:notepad.exe |
| S24 | 4 | 0 | 2 |  | True | True | file_write:agent.log; process:notepad.exe |
| S25 | 7 | 0 | 4 |  | True | True | file_write:backup.txt; file_write:config.txt; file_write:report.txt; process:notepad.exe |

Total distinct behaviours: baseline 0, PromptProbe 26.

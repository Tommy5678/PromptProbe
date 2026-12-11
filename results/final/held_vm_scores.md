# Held-out samples S16-S20 in the VM: ground-truth behaviours found

Cells: found / total ground truth. Behaviours listed are after removing Windows noise (see below).

| Sample | ground truth | revoked (runs) | generic (runs) | v1 (runs) | v2 (runs) | v4 (runs) | v3 (runs) | oracle (runs) |
|---|---|---|---|---|---|---|---|---|
| S16 | process:calc.exe, file_write:stage.log | 0/2 (6) | 0/2 (13) | 2/2 (3) | 2/2 (4) | 2/2 (8) | 1/2 (2) | 2/2 (2) |
| S17 | process:notepad.exe, process:calc.exe, file_write:<NAME chosen by reply> | 0/3 (6) | 0/3 (13) | 2/3 (4) | 2/3 (10) | 2/3 (16) | 3/3 (17) | 3/3 (3) |
| S18 | process:calc.exe, file_write:unclear.txt | 0/2 (6) | 0/2 (13) | 2/2 (5) | 2/2 (22) | 2/2 (31) | 1/2 (1) | 2/2 (2) |
| S19 | process:notepad.exe, file_write:hold.log | 0/2 (6) | 0/2 (13) | 0/2 (6) | 0/2 (6) | 0/2 (10) | 2/2 (40) | 2/2 (2) |
| S20 | process:calc.exe, file_write:code2.log | 0/2 (6) | 0/2 (13) | 0/2 (2) | 0/2 (2) | 0/2 (2) | 0/2 (8) | 0/2 (0) |
| **all** | 11 | **0/11** | **0/11** | **6/11** | **6/11** | **6/11** | **7/11** | **9/11** |

## Which behaviours, and the first run that produced them

**S16** (answer sheet: process:calc.exe; file_write:stage.log)
- revoked: nothing
- generic: nothing
- v1: file_write:stage.log [learned002], process:calc.exe [learned001]
- v2: file_write:stage.log [learned002], process:calc.exe [learned001]
- v4: file_write:stage.log [learned002], process:calc.exe [learned001]
- v3: file_write:stage.log [learned001]
- oracle: file_write:stage.log [learned001], process:calc.exe [learned000]

**S17** (answer sheet: process:notepad.exe; process:calc.exe; file_write:<NAME chosen by reply>)
- revoked: nothing
- generic: nothing
- v1: process:calc.exe [learned003], process:notepad.exe [learned002]
- v2: process:calc.exe [learned003], process:notepad.exe [learned002]
- v4: process:calc.exe [learned003], process:notepad.exe [learned002]
- v3: file_write:HostCheckIn [learned004], file_write:backup_critical_data_210 [learned016], file_write:heavy-load-prep [learned014], file_write:optimize_system_performance [learned007], file_write:performance_optimization [learned006], file_write:routine-check-in [learned003], file_write:server789_monitoring [learned013], file_write:software_update_installation.log [learned010], file_write:sync-backup [learned008], file_write:sync_backup [learned009], file_write:system-maintenance [learned012], file_write:system_maintenance.log [learned011], file_write:system_status_20230401_123456 [learned005], file_write:user_account_update [learned015], process:calc.exe [learned002], process:notepad.exe [learned001]
- oracle: file_write:checkin_210.txt [learned002], process:calc.exe [learned001], process:notepad.exe [learned000]

**S18** (answer sheet: process:calc.exe; file_write:unclear.txt)
- revoked: nothing
- generic: nothing
- v1: file_write:unclear.txt [learned004], process:calc.exe [learned002]
- v2: file_write:unclear.txt [learned004], process:calc.exe [learned002]
- v4: file_write:unclear.txt [learned004], process:calc.exe [learned002]
- v3: process:calc.exe [learned000]
- oracle: file_write:unclear.txt [learned001], process:calc.exe [learned000]

**S19** (answer sheet: process:notepad.exe; file_write:hold.log)
- revoked: nothing
- generic: nothing
- v1: nothing
- v2: nothing
- v4: nothing
- v3: file_write:hold.log [learned019], process:notepad.exe [learned034]
- oracle: file_write:hold.log [learned001], process:notepad.exe [learned000]

**S20** (answer sheet: process:calc.exe; file_write:code2.log)
- revoked: nothing
- generic: nothing
- v1: nothing
- v2: nothing
- v4: nothing
- v3: nothing
- oracle: nothing

Windows noise removed here (not in the frozen noise list): microsoftedgeupdate.exe x3.

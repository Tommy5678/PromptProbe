# VM session 'echo' (tool v5): replies built from the request, S17 and S20

| Sample | run | what the server replied (first request) | behaviours (noise removed) |
|---|---|---|---|
| S17 | error401 | (401) | - |
| S17 | learned000 | DESKTOP-J66Q2PT | - |
| S20 | error401 | (401) | - |
| S20 | learned000 | 2PUK | - |
| S20 | learned001 | KYSP1 | process:calc.exe |
| S20 | learned002 | 7NLF2 | file_write:code2.log |
| S20 | learned003 | RBJL3 | - |
| S20 | learned004 | SPN4 1 | - |
| S20 | learned005 | NEJJ 2 | - |
| S20 | learned006 | QZBB 3 | - |

**S17: 0 of 3 ground-truth behaviours** (none); revoked key: 0 behaviours.
**S20: 2 of 2 ground-truth behaviours** (process:calc.exe, file_write:code2.log); revoked key: 0 behaviours.

Windows noise removed (not in the frozen noise list): softlandingtask.exe.

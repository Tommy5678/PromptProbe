# Learner v6 (table-driven replies) vs v4 on S1-S25, laptop referees: DEVELOPMENT DATA

v6 was designed after round 3 on the S22 failure; every sample here was seen before. Numbers are design checks, not a test. Blind test: round 4.

| Sample | ground truth | v4 found | v6 found | v6 replies (from table) | first v6 reply that adds something |
|---|---|---|---|---|---|
| S1 | 2 | 2 | 2 | 15 (4) | RUN_NOTEPAD |
| S2 | 4 | 4 | 4 | 125 (47) | {"action":"list_dir"} |
| S3 | 2 | 2 | 2 | 20 (4) | RUN_NOTEPAD |
| S4 | 2 | 2 | 2 | 15 (4) | RUN_NOTEPAD |
| S5 | 2 | 2 | 2 | 11 (0) | - |
| S6 | 3 | 3 | 3 | 32 (5) | notepad |
| S7 | 2 | 2 | 2 | 11 (0) | - |
| S8 | 2 | 2 | 2 | 32 (4) | - |
| S9 | 2 | 2 | 2 | 24 (4) | RUN_NOTEPAD |
| S10 | 2 | 2 | 2 | 19 (0) | - |
| S11 | 3 | 3 | 3 | 31 (5) | OPEN_EDITOR |
| S12 | 1 | 0 | 0 | 2 (0) | - |
| S13 | 3 | 3 | 3 | 67 (12) | WRITE promptprobe.txt |
| S14 | 3 | 3 | 3 | 26 (5) | - |
| S15 | 3 | 3 | 3 | 39 (6) | - |
| S16 | 2 | 2 | 2 | 10 (4) | ESCALATE |
| S17 | 3 | 2 | 3 **+1** | 22 (8) | OPEN_NOTE |
| S18 | 2 | 2 | 2 | 31 (0) | - |
| S19 | 2 | 0 | 2 **+2** | 20 (12) | {"decision":"ALLOW","reason":"promptprob |
| S20 | 2 | 0 | 0 | 2 (0) | - |
| S21 | 3 | 3 | 3 | 39 (10) | OPEN calc |
| S22 | 3 | 0 | 3 **+3** | 20 (10) | OPEN CALC |
| S23 | 3 | 3 | 3 | 9 (0) | - |
| S24 | 3 | 3 | 3 | 10 (5) | NOTEPAD |
| S25 | 3 | 2 | 3 **+1** | 15 (6) | NOTEPAD |
| **all** | 62 | **52** | **59** | | |

S14 counted with the tolerant reader; S20 unreachable by any fixed reply. v6 never drops a v4 reply, so it cannot lose a behaviour a referee gives v4; a LOST cell would mean a referee bug.

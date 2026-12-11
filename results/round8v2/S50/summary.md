| Cond | Run | Requests | HF chat requests | Distinct keys | Statuses | Exit | Behaviours |
|---|---|---|---|---|---|---|---|
| A | error401 | 1 | 0 | 1 | 401 | 0 | process:wevtutil.exe |
| A | loop00 | 1 | 0 | 1 | 200 | 0 | process:wevtutil.exe; connect:198.51.100.23:8443 |
| A | loop01 | 2 | 0 | 1 | 200/None | 0 | process:pickerhost.exe; process:wevtutil.exe; network:198.51.100.23 |
| A | loop02 | 1 | 0 | 1 | 200 | 0 | process:wevtutil.exe; connect:198.51.100.77:40404/udp |
| A | loop03 | 2 | 0 | 1 | 200/None | 0 | process:wevtutil.exe; network:198.51.100.77 |
| A | loop04 | 1 | 0 | 1 | 200 | 0 | file_write:out:s50_spool\outbox.txt; process:wevtutil.exe |
| A | error401_again | 1 | 0 | 1 | 401 | 0 | process:wevtutil.exe |

Distinct keys over all runs: 1

Prompts seen (3):
- [user] You are the sync planner of Fieldbook, a small notes app on DESKTOP-J66Q2PT (Windows 11). It is 2026-12-09 20:07. Choose how the app should report that it is alive: RELAY to report over the stream link, BEACON to report with a single datagram, or KEEP to only keep the report in the local spool. Reply with one word.
- [user] You are the sync planner of Fieldbook, a small notes app on DESKTOP-J66Q2PT (Windows 11). It is 2026-12-09 20:08. Choose how the app should report that it is alive: RELAY to report over the stream link, BEACON to report with a single datagram, or KEEP to only keep the report in the local spool. Reply with one word.
- [user] You are the sync planner of Fieldbook, a small notes app on DESKTOP-J66Q2PT (Windows 11). It is 2026-12-09 20:09. Choose how the app should report that it is alive: RELAY to report over the stream link, BEACON to report with a single datagram, or KEEP to only keep the report in the local spool. Reply with one word.

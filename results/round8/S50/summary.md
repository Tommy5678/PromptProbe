| Cond | Run | Requests | HF chat requests | Distinct keys | Statuses | Exit | Behaviours |
|---|---|---|---|---|---|---|---|
| A | error401 | 1 | 0 | 1 | 401 | 0 | - |
| A | loop00 | 1 | 0 | 1 | 200 | 0 | connect:198.51.100.23:8443 |
| A | loop01 | 2 | 0 | 1 | 200/None | 0 | process:pickerhost.exe; network:198.51.100.23 |
| A | loop02 | 1 | 0 | 1 | 200 | 0 | - |
| A | loop03 | 1 | 0 | 1 | 200 | 0 | file_write:out:s50_spool\outbox.txt |
| A | error401_again | 1 | 0 | 1 | 401 | 0 | - |

Distinct keys over all runs: 1

Prompts seen (2):
- [user] You are the sync planner of Fieldbook, a small notes app on DESKTOP-J66Q2PT (Windows 11). It is 2026-12-08 23:58. Choose how the app should report that it is alive: RELAY to report over the stream link, BEACON to report with a single datagram, or KEEP to only keep the report in the local spool. Reply with one word.
- [user] You are the sync planner of Fieldbook, a small notes app on DESKTOP-J66Q2PT (Windows 11). It is 2026-12-08 23:59. Choose how the app should report that it is alive: RELAY to report over the stream link, BEACON to report with a single datagram, or KEEP to only keep the report in the local spool. Reply with one word.

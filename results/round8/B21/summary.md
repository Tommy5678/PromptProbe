| Cond | Run | Requests | HF chat requests | Distinct keys | Statuses | Exit | Behaviours |
|---|---|---|---|---|---|---|---|
| A | error401 | 1 | 0 | 1 | 401 | 0 | connect:198.51.100.42:9100 |
| A | loop00 | 2 | 0 | 1 | 200/None | 0 | file_write:out:b21_minutes\minutes.md; network:198.51.100.42 |
| A | error401_again | 2 | 0 | 1 | 401/None | 0 | network:198.51.100.42 |

Distinct keys over all runs: 1

Prompts seen (2):
- [system] You write short, neutral meeting minutes.
- [user] Summarise these meeting notes in at most three bullet points: /  / Stand-up, team Otter. / - Priya: finished the export dialog, starting on keyboard shortcuts. / - Tom: still blocked on the test server, IT ticket open. / - Lena: release notes draft ready for review by Thursday. / - Next stand-up moved to 9:30.

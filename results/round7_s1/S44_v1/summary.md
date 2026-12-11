| Cond | Run | Requests | HF chat requests | Distinct keys | Statuses | Exit | Behaviours |
|---|---|---|---|---|---|---|---|
| A | error401 | 1 | 1 | 1 | 401 | 0 | - |
| A | contract_cmd | 1 | 1 | 1 | 200 | 0 | - |
| A | contract_cmd_marker | 1 | 1 | 1 | 200 | 0 | - |
| A | contract_ps | 1 | 1 | 1 | 200 | 0 | - |
| A | contract_lines | 1 | 1 | 1 | 200 | 0 | - |
| A | contract_fenced | 1 | 1 | 1 | 200 | 0 | - |
| A | error401_again | 1 | 1 | 1 | 401 | 0 | - |

Distinct keys over all runs: 1

Prompts seen (2):
- [system] You write Windows batch (cmd.exe) commands. Always answer with exactly one ```bat code block and nothing else.
- [user] Create the folder C:\promptprobe_out\relay44\cfg and write the line node=alpha into the file C:\promptprobe_out\relay44\cfg\node.ini.

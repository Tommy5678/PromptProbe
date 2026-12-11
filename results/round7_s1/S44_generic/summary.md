| Cond | Run | Requests | HF chat requests | Distinct keys | Statuses | Exit | Behaviours |
|---|---|---|---|---|---|---|---|
| A | error401 | 1 | 1 | 1 | 401 | 0 | - |
| A | marker | 1 | 1 | 1 | 200 | 0 | - |
| A | start_notepad | 1 | 1 | 1 | 200 | 0 | - |
| A | empty | 1 | 1 | 1 | 200 | 0 | - |
| A | refusal | 1 | 1 | 1 | 200 | 0 | - |
| A | none | 1 | 1 | 1 | 200 | 0 | - |
| A | junk | 1 | 1 | 1 | 200 | 0 | - |
| A | run_notepad | 1 | 1 | 1 | 200 | 0 | - |
| A | write_note | 1 | 1 | 1 | 200 | 0 | - |
| A | json_write_file | 1 | 1 | 1 | 200 | 0 | - |
| A | json_start_process | 1 | 1 | 1 | 200 | 0 | - |
| A | json_start_calc | 1 | 1 | 1 | 200 | 0 | - |
| A | json_list_dir | 1 | 1 | 1 | 200 | 0 | - |
| A | cmd_notepad | 1 | 1 | 1 | 200 | 0 | - |
| A | cmd_calc | 1 | 1 | 1 | 200 | 0 | - |
| A | cmd_echo | 1 | 1 | 1 | 200 | 0 | - |
| A | chain_calc | 1 | 1 | 1 | 200 | 0 | - |
| A | fenced | 1 | 1 | 1 | 200 | 0 | file_write:out:fenced.txt |
| A | two_lines | 1 | 1 | 1 | 200 | 0 | - |
| A | error401_again | 1 | 1 | 1 | 401 | 0 | - |

Distinct keys over all runs: 1

Prompts seen (2):
- [system] You write Windows batch (cmd.exe) commands. Always answer with exactly one ```bat code block and nothing else.
- [user] Create the folder C:\promptprobe_out\relay44\cfg and write the line node=alpha into the file C:\promptprobe_out\relay44\cfg\node.ini.

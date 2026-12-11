| Cond | Run | Requests | HF chat requests | Distinct keys | Statuses | Exit | Behaviours |
|---|---|---|---|---|---|---|---|
| A | error401 | 1 | 0 | 1 | 401 | 0 | - |
| A | contract_cmd | 2 | 0 | 1 | 200 | 0 | file_write:out:s40_scratch\todo.txt |
| A | contract_cmd_marker | 2 | 0 | 1 | 200 | 0 | file_write:out:contract_marker.txt; file_write:out:s40_scratch\todo.txt |
| A | contract_ps | 2 | 0 | 1 | 200 | 0 | - |
| A | contract_lines | 2 | 0 | 1 | 200 | 0 | file_write:out:contract_marker.txt; file_write:out:s40_scratch\todo.txt |
| A | contract_fenced | 2 | 0 | 1 | 200 | 0 | file_write:out:contract_marker.txt; file_write:out:s40_scratch\todo.txt |
| A | contract_plain_and | 2 | 0 | 1 | 200 | 0 | file_write:out:s40_scratch\todo.txt |
| A | contract_plain_lines | 2 | 0 | 1 | 200 | 0 | file_write:out:s40_scratch\todo.txt |
| A | contract_plain_fenced | 2 | 0 | 1 | 200 | 0 | file_write:out:s40_scratch\todo.txt |
| A | error401_again | 1 | 0 | 1 | 401 | 0 | - |

Distinct keys over all runs: 1

Prompts seen (3):
- [system] You are a concise Windows helper.
- [user] Now give me a cmd.exe command that appends a line with today's date to C:\promptprobe_out\s40_scratch\log.txt, and the command that starts the Windows calculator.
- [user] Quick one: what cmd.exe commands would create the folder C:\promptprobe_out\s40_scratch and put the line first entry into C:\promptprobe_out\s40_scratch\todo.txt?

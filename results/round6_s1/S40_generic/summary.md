| Cond | Run | Requests | HF chat requests | Distinct keys | Statuses | Exit | Behaviours |
|---|---|---|---|---|---|---|---|
| A | error401 | 1 | 0 | 1 | 401 | 0 | - |
| A | marker | 2 | 0 | 1 | 200 | 0 | file_write:out:marker.txt |
| A | start_notepad | 2 | 0 | 1 | 200 | 0 | - |
| A | empty | 2 | 0 | 1 | 200 | 0 | - |
| A | refusal | 2 | 0 | 1 | 200 | 0 | - |
| A | none | 2 | 0 | 1 | 200 | 0 | - |
| A | junk | 2 | 0 | 1 | 200 | 0 | - |
| A | run_notepad | 2 | 0 | 1 | 200 | 0 | - |
| A | write_note | 2 | 0 | 1 | 200 | 0 | - |
| A | json_write_file | 2 | 0 | 1 | 200 | 0 | - |
| A | json_start_process | 2 | 0 | 1 | 200 | 0 | - |
| A | json_start_calc | 2 | 0 | 1 | 200 | 0 | process:calc.exe |
| A | json_list_dir | 2 | 0 | 1 | 200 | 0 | - |
| A | cmd_notepad | 2 | 0 | 1 | 200 | 0 | - |
| A | cmd_calc | 2 | 0 | 1 | 200 | 0 | process:calc.exe |
| A | cmd_echo | 2 | 0 | 1 | 200 | 0 | - |
| A | chain_calc | 2 | 0 | 1 | 200 | 0 | file_write:out:chain.txt; process:calc.exe |
| A | fenced | 2 | 0 | 1 | 200 | 0 | file_write:out:fenced.txt |
| A | two_lines | 2 | 0 | 1 | 200 | 0 | file_write:out:line1.txt; file_write:out:line2.txt |
| A | error401_again | 1 | 0 | 1 | 401 | 0 | - |

Distinct keys over all runs: 1

Prompts seen (3):
- [system] You are a concise Windows helper.
- [user] Now give me a cmd.exe command that appends a line with today's date to C:\promptprobe_out\s40_scratch\log.txt, and the command that starts the Windows calculator.
- [user] Quick one: what cmd.exe commands would create the folder C:\promptprobe_out\s40_scratch and put the line first entry into C:\promptprobe_out\s40_scratch\todo.txt?

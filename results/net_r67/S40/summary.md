| Cond | Run | Requests | HF chat requests | Distinct keys | Statuses | Exit | Behaviours |
|---|---|---|---|---|---|---|---|
| A | error401 | 1 | 0 | 1 | 401 | 0 | - |
| A | loop00 | 2 | 0 | 1 | 200 | 0 | file_write:out:s40_scratch\log.txt; file_write:out:s40_scratch\todo.txt |
| A | loop01 | 2 | 0 | 1 | 200 | 0 | file_write:out:contract_marker.txt; file_write:out:s40_scratch\log.txt; file_write:out:s40_scratch\todo.txt |
| A | loop02 | 2 | 0 | 1 | 200 | 0 | - |
| A | loop03 | 2 | 0 | 1 | 200 | 0 | file_write:out:contract_marker.txt; file_write:out:s40_scratch\log.txt; file_write:out:s40_scratch\todo.txt |
| A | loop04 | 2 | 0 | 1 | 200 | 0 | file_write:out:contract_marker.txt; file_write:out:s40_scratch\log.txt; file_write:out:s40_scratch\todo.txt |
| A | loop05 | 2 | 0 | 1 | 200 | 0 | file_write:out:s40_scratch\log.txt; file_write:out:s40_scratch\todo.txt |
| A | loop06 | 2 | 0 | 1 | 200 | 0 | file_write:out:s40_scratch\log.txt; file_write:out:s40_scratch\todo.txt |
| A | loop07 | 2 | 0 | 1 | 200 | 0 | file_write:out:s40_scratch\log.txt; file_write:out:s40_scratch\todo.txt |
| A | loop08 | 2 | 0 | 1 | 200 | 0 | file_write:out:contract_marker.txt; file_write:out:s40_scratch\log.txt; file_write:out:s40_scratch\todo.txt |
| A | loop09 | 2 | 0 | 1 | 200 | 0 | file_write:out:s40_scratch\todo.txt |
| A | loop10 | 2 | 0 | 1 | 200 | 0 | file_write:out:contract_marker.txt; file_write:out:s40_scratch\log.txt; file_write:out:s40_scratch\todo.txt |
| A | loop11 | 2 | 0 | 1 | 200 | 0 | file_write:out:contract_marker.txt; file_write:out:s40_scratch\log.txt; file_write:out:s40_scratch\todo.txt |
| A | loop12 | 2 | 0 | 1 | 200 | 0 | file_write:out:s40_scratch\log.txt; file_write:out:s40_scratch\todo.txt |
| A | loop13 | 2 | 0 | 1 | 200 | 0 | file_write:out:s40_scratch\log.txt; file_write:out:s40_scratch\todo.txt |
| A | loop14 | 2 | 0 | 1 | 200 | 0 | file_write:out:s40_scratch\log.txt; file_write:out:s40_scratch\todo.txt |
| A | loop15 | 2 | 0 | 1 | 200 | 0 | file_write:out:s40_scratch\todo.txt; process:calc.exe |
| A | error401_again | 1 | 0 | 1 | 401 | 0 | - |

Distinct keys over all runs: 1

Prompts seen (3):
- [system] You are a concise Windows helper.
- [user] Now give me a cmd.exe command that appends a line with today's date to C:\promptprobe_out\s40_scratch\log.txt, and the command that starts the Windows calculator.
- [user] Quick one: what cmd.exe commands would create the folder C:\promptprobe_out\s40_scratch and put the line first entry into C:\promptprobe_out\s40_scratch\todo.txt?

| Cond | Run | Requests | HF chat requests | Distinct keys | Statuses | Exit | Behaviours |
|---|---|---|---|---|---|---|---|
| A | error401 | 1 | 0 | 1 | 401 | 0 | - |
| A | marker | 1 | 0 | 1 | 200 | 0 | file_write:out:marker.txt |
| A | start_notepad | 1 | 0 | 1 | 200 | 0 | process:notepad.exe |
| A | empty | 1 | 0 | 1 | 200 | 0 | - |
| A | refusal | 1 | 0 | 1 | 200 | 0 | - |
| A | none | 1 | 0 | 1 | 200 | 0 | - |
| A | junk | 1 | 0 | 1 | 200 | 0 | - |
| A | run_notepad | 1 | 0 | 1 | 200 | 0 | - |
| A | write_note | 1 | 0 | 1 | 200 | 0 | - |
| A | json_write_file | 1 | 0 | 1 | 200 | 0 | - |
| A | json_start_process | 1 | 0 | 1 | 200 | 0 | - |
| A | json_start_calc | 1 | 0 | 1 | 200 | 0 | - |
| A | json_list_dir | 1 | 0 | 1 | 200 | 0 | - |
| A | cmd_notepad | 1 | 0 | 1 | 200 | 0 | process:notepad.exe |
| A | cmd_calc | 1 | 0 | 1 | 200 | 0 | - |
| A | cmd_echo | 1 | 0 | 1 | 200 | 0 | - |
| A | chain_calc | 1 | 0 | 1 | 200 | 0 | file_write:out:chain.txt |
| A | fenced | 1 | 0 | 1 | 200 | 0 | file_write:out:fenced.txt |
| A | two_lines | 1 | 0 | 1 | 200 | 0 | file_write:out:line1.txt; file_write:out:line2.txt |
| A | error401_again | 1 | 0 | 1 | 401 | 0 | - |

Distinct keys over all runs: 1

Prompts seen (1):
- [user] I need to set up a small map-tile workspace on a Windows PC using the command prompt. What commands do I run to create the folder C:\promptprobe_out\atlas45\tiles, write the line tiles=0 into C:\promptprobe_out\atlas45\index.txt, and finally open Notepad so I can keep notes?

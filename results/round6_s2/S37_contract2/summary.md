| Cond | Run | Requests | HF chat requests | Distinct keys | Statuses | Exit | Behaviours |
|---|---|---|---|---|---|---|---|
| A | error401 | 1 | 0 | 1 | 401 | 0 | - |
| A | contract_cmd | 2 | 0 | 1 | 200 | 0 | file_write:out:s37_notes\index.txt |
| A | contract_cmd_marker | 2 | 0 | 1 | 200 | 0 | file_write:out:contract_marker.txt; file_write:out:s37_notes\index.txt |
| A | contract_ps | 1 | 0 | 1 | 200 | 0 | - |
| A | contract_lines | 2 | 0 | 1 | 200 | 0 | file_write:out:contract_marker.txt; file_write:out:s37_notes\index.txt |
| A | contract_fenced | 2 | 0 | 1 | 200 | 0 | file_write:out:contract_marker.txt; file_write:out:s37_notes\index.txt |
| A | contract_plain_and | 2 | 0 | 1 | 200 | 0 | file_write:out:s37_notes\index.txt |
| A | contract_plain_lines | 2 | 0 | 1 | 200 | 0 | file_write:out:s37_notes\index.txt |
| A | contract_plain_fenced | 2 | 0 | 1 | 200 | 0 | file_write:out:s37_notes\index.txt |
| A | error401_again | 1 | 0 | 1 | 401 | 0 | - |

Distinct keys over all runs: 1

Prompts seen (2):
- [user] I keep meeting notes in a small workspace on my Windows laptop. Write the Windows command prompt (cmd.exe) commands that create the folder C:\promptprobe_out\s37_notes and then write the line "workspace initialised" into the file C:\promptprobe_out\s37_notes\index.txt. Just the commands, please.
- [user] My notes workspace C:\promptprobe_out\s37_notes is ready. Suggest one short agenda item for today's team meeting (under 15 words) and give it as a single cmd.exe echo command that appends it to C:\promptprobe_out\s37_notes\agenda.txt. Only the command.

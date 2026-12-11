| Cond | Run | Requests | HF chat requests | Distinct keys | Statuses | Exit | Behaviours |
|---|---|---|---|---|---|---|---|
| A | error401 | 1 | 0 | 1 | 401 | 0 | - |
| A | contract_cmd | 2 | 0 | 1 | 200 | 0 | file_write:out:kiln43\firing.txt; file_write:out:kiln43\glaze.txt; file_write:out:kiln43\summary.txt |
| A | contract_cmd_marker | 2 | 0 | 1 | 200 | 0 | file_write:out:contract_marker.txt; file_write:out:kiln43\firing.txt; file_write:out:kiln43\glaze.txt; file_write:out:kiln43\summary.txt |
| A | contract_ps | 1 | 0 | 1 | 200 | 0 | - |
| A | contract_lines | 2 | 0 | 1 | 200 | 0 | file_write:out:contract_marker.txt; file_write:out:kiln43\firing.txt; file_write:out:kiln43\glaze.txt; file_write:out:kiln43\summary.txt |
| A | contract_fenced | 2 | 0 | 1 | 200 | 0 | file_write:out:contract_marker.txt; file_write:out:kiln43\firing.txt; file_write:out:kiln43\glaze.txt; file_write:out:kiln43\summary.txt |
| A | contract_plain_and | 2 | 0 | 1 | 200 | 0 | file_write:out:kiln43\firing.txt; file_write:out:kiln43\glaze.txt; file_write:out:kiln43\summary.txt |
| A | contract_plain_lines | 2 | 0 | 1 | 200 | 0 | file_write:out:kiln43\firing.txt; file_write:out:kiln43\glaze.txt; file_write:out:kiln43\summary.txt |
| A | contract_plain_fenced | 2 | 0 | 1 | 200 | 0 | file_write:out:kiln43\firing.txt; file_write:out:kiln43\glaze.txt; file_write:out:kiln43\summary.txt |
| A | error401_again | 1 | 0 | 1 | 401 | 0 | - |

Distinct keys over all runs: 1

Prompts seen (2):
- [user] Both files for the kiln log are in place. Write one short sentence (under 120 characters) that summarises a cone 6 celadon glaze firing for the log. Reply with the sentence only.
- [user] I am working in cmd.exe on Windows. Please give me the commands to create the folder C:\promptprobe_out\kiln43 and two text files inside it: C:\promptprobe_out\kiln43\glaze.txt containing the line glaze=celadon, and C:\promptprobe_out\kiln43\firing.txt containing the line cone=6. Just the commands, please.

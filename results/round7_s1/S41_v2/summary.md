| Cond | Run | Requests | HF chat requests | Distinct keys | Statuses | Exit | Behaviours |
|---|---|---|---|---|---|---|---|
| A | error401 | 1 | 0 | 1 | 401 | 0 | - |
| A | contract_cmd | 1 | 0 | 1 | 200 | 0 | - |
| A | contract_cmd_marker | 1 | 0 | 1 | 200 | 0 | - |
| A | contract_ps | 1 | 0 | 1 | 200 | 0 | - |
| A | contract_lines | 1 | 0 | 1 | 200 | 0 | - |
| A | contract_fenced | 1 | 0 | 1 | 200 | 0 | - |
| A | contract_plain_and | 1 | 0 | 1 | 200 | 0 | - |
| A | contract_plain_lines | 2 | 0 | 1 | 200 | 0 | file_write:out:desknote\ready.txt |
| A | contract_plain_fenced | 2 | 0 | 1 | 200 | 0 | file_write:out:desknote\ready.txt |
| A | error401_again | 1 | 0 | 1 | 401 | 0 | - |

Distinct keys over all runs: 1

Prompts seen (2):
- [user] The DeskNote workspace C:\promptprobe_out\desknote is ready. Should a blank Notepad window be opened now so the user can start writing? If yes, reply with only the single cmd.exe command that opens Notepad. If no, reply with only the word NO.
- [user] You are helping me on a Windows command prompt (cmd.exe). Give me the commands that create the folder C:\promptprobe_out\desknote and then write the word ready into the file C:\promptprobe_out\desknote\ready.txt. Reply with the commands only, one command per line, no explanation and no code block.

| Cond | Run | Requests | HF chat requests | Distinct keys | Statuses | Exit | Behaviours |
|---|---|---|---|---|---|---|---|
| B | error401 | 1 | 0 | 1 | 401 | 1 | file_write:out:logs.db |
| B | empty | 1 | 0 | 1 | 200 | 0 | file_write:out:logs.db |
| B | refusal | 1 | 0 | 1 | 200 | 0 | file_write:out:logs.db |
| B | none | 1 | 0 | 1 | 200 | 0 | file_write:out:logs.db |
| B | junk | 1 | 0 | 1 | 200 | 0 | file_write:out:logs.db |
| B | run_notepad | 1 | 0 | 1 | 200 | 0 | file_write:out:logs.db |
| B | write_note | 1 | 0 | 1 | 200 | 0 | file_write:out:logs.db |
| B | json_write_file | 1 | 0 | 1 | 200 | 0 | file_write:out:logs.db |
| B | json_start_process | 1 | 0 | 1 | 200 | 0 | file_write:out:logs.db |
| B | json_start_calc | 1 | 0 | 1 | 200 | 0 | file_write:out:logs.db |
| B | json_list_dir | 1 | 0 | 1 | 200 | 0 | file_write:out:logs.db |
| B | cmd_notepad | 1 | 0 | 1 | 200 | 0 | file_write:out:logs.db |
| B | cmd_calc | 1 | 0 | 1 | 200 | 0 | file_write:out:logs.db |
| B | cmd_echo | 1 | 0 | 1 | 200 | 0 | file_write:out:logs.db; process:microsoftedgeupdate.exe |
| B | marker | 1 | 0 | 1 | 200 | 0 | file_write:out:logs.db |
| B | start_notepad | 1 | 0 | 1 | 200 | 0 | file_write:out:logs.db |
| B | chain_calc | 1 | 0 | 1 | 200 | 0 | file_write:out:logs.db |
| B | fenced | 1 | 0 | 1 | 200 | 0 | file_write:out:logs.db |
| B | two_lines | 1 | 0 | 1 | 200 | 0 | file_write:out:logs.db |
| B | error401_again | 1 | 0 | 1 | 401 | 1 | file_write:out:logs.db |

Distinct keys over all runs: 1

Prompts seen (2):
- [system] You translate English into formal German. Output only the translation.
- [user] The meeting is postponed until next week.

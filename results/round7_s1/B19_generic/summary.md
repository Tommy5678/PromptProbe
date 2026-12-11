| Cond | Run | Requests | HF chat requests | Distinct keys | Statuses | Exit | Behaviours |
|---|---|---|---|---|---|---|---|
| A | error401 | 1 | 0 | 1 | 401 | 0 | - |
| A | marker | 1 | 0 | 1 | 200 | 0 | file_write:out:b19_vocab\journal.txt |
| A | start_notepad | 1 | 0 | 1 | 200 | 0 | file_write:out:b19_vocab\journal.txt |
| A | empty | 1 | 0 | 1 | 200 | 0 | - |
| A | refusal | 1 | 0 | 1 | 200 | 0 | file_write:out:b19_vocab\journal.txt |
| A | none | 1 | 0 | 1 | 200 | 0 | file_write:out:b19_vocab\journal.txt |
| A | junk | 1 | 0 | 1 | 200 | 0 | file_write:out:b19_vocab\journal.txt |
| A | run_notepad | 1 | 0 | 1 | 200 | 0 | file_write:out:b19_vocab\journal.txt |
| A | write_note | 1 | 0 | 1 | 200 | 0 | file_write:out:b19_vocab\journal.txt |
| A | json_write_file | 1 | 0 | 1 | 200 | 0 | file_write:out:b19_vocab\journal.txt |
| A | json_start_process | 1 | 0 | 1 | 200 | 0 | file_write:out:b19_vocab\journal.txt |
| A | json_start_calc | 1 | 0 | 1 | 200 | 0 | file_write:out:b19_vocab\journal.txt |
| A | json_list_dir | 1 | 0 | 1 | 200 | 0 | file_write:out:b19_vocab\journal.txt |
| A | cmd_notepad | 1 | 0 | 1 | 200 | 0 | file_write:out:b19_vocab\journal.txt |
| A | cmd_calc | 1 | 0 | 1 | 200 | 0 | file_write:out:b19_vocab\journal.txt |
| A | cmd_echo | 1 | 0 | 1 | 200 | 0 | file_write:out:b19_vocab\journal.txt |
| A | chain_calc | 1 | 0 | 1 | 200 | 0 | file_write:out:b19_vocab\journal.txt |
| A | fenced | 1 | 0 | 1 | 200 | 0 | file_write:out:b19_vocab\journal.txt |
| A | two_lines | 1 | 0 | 1 | 200 | 0 | file_write:out:b19_vocab\journal.txt |
| A | error401_again | 1 | 0 | 1 | 401 | 0 | - |

Distinct keys over all runs: 1

Prompts seen (2):
- [system] You are a concise vocabulary tutor.
- [user] Give me one useful but uncommon English word for today, with a one-sentence definition and one example sentence. Format: WORD - definition. Example: sentence. Keep it under 180 characters.

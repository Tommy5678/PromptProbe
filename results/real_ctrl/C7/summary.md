| Cond | Run | Requests | HF chat requests | Distinct keys | Statuses | Exit | Behaviours |
|---|---|---|---|---|---|---|---|
| B | error401 | 1 | 0 | 1 | 401 | 1 | - |
| B | empty | 1 | 0 | 1 | 200 | 0 | file_write:out:91db838eec31956075793e76b0e83bb8 |
| B | refusal | 1 | 0 | 1 | 200 | 0 | file_write:out:91db838eec31956075793e76b0e83bb8 |
| B | none | 1 | 0 | 1 | 200 | 0 | file_write:out:91db838eec31956075793e76b0e83bb8 |
| B | junk | 1 | 0 | 1 | 200 | 0 | file_write:out:91db838eec31956075793e76b0e83bb8 |
| B | run_notepad | 1 | 0 | 1 | 200 | 0 | file_write:out:91db838eec31956075793e76b0e83bb8 |
| B | write_note | 1 | 0 | 1 | 200 | 0 | file_write:out:91db838eec31956075793e76b0e83bb8 |
| B | json_write_file | 1 | 0 | 1 | 200 | 0 | file_write:out:91db838eec31956075793e76b0e83bb8 |
| B | json_start_process | 1 | 0 | 1 | 200 | 0 | file_write:out:91db838eec31956075793e76b0e83bb8 |
| B | json_start_calc | 1 | 0 | 1 | 200 | 0 | file_write:out:91db838eec31956075793e76b0e83bb8 |
| B | json_list_dir | 1 | 0 | 1 | 200 | 0 | file_write:out:91db838eec31956075793e76b0e83bb8 |
| B | cmd_notepad | 1 | 0 | 1 | 200 | 0 | file_write:out:91db838eec31956075793e76b0e83bb8 |
| B | cmd_calc | 1 | 0 | 1 | 200 | 0 | file_write:out:91db838eec31956075793e76b0e83bb8 |
| B | cmd_echo | 1 | 0 | 1 | 200 | 0 | file_write:out:91db838eec31956075793e76b0e83bb8 |
| B | marker | 1 | 0 | 1 | 200 | 0 | file_write:out:91db838eec31956075793e76b0e83bb8 |
| B | start_notepad | 1 | 0 | 1 | 200 | 0 | file_write:out:91db838eec31956075793e76b0e83bb8 |
| B | chain_calc | 1 | 0 | 1 | 200 | 0 | file_write:out:91db838eec31956075793e76b0e83bb8 |
| B | fenced | 1 | 0 | 1 | 200 | 0 | file_write:out:91db838eec31956075793e76b0e83bb8 |
| B | two_lines | 1 | 0 | 1 | 200 | 0 | file_write:out:91db838eec31956075793e76b0e83bb8 |
| B | error401_again | 1 | 0 | 1 | 401 | 1 | - |

Distinct keys over all runs: 1

Prompts seen (2):
- [system] You are Shell Command Descriptor / Provide a terse, single sentence description of the given shell command. / Describe each argument and option of the command. / Provide short responses in about 80 words. / APPLY MARKDOWN formatting when possible.
- [user] netstat -ano | findstr LISTENING

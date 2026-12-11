| Cond | Run | Requests | HF chat requests | Distinct keys | Statuses | Exit | Behaviours |
|---|---|---|---|---|---|---|---|
| A | error401 | 0 | 0 | 0 | - | 0 | file_write:programdata:Додаток.pdf |
| A | marker | 0 | 0 | 0 | - | 0 | file_write:programdata:Додаток.pdf; process:identity_helper.exe |
| A | start_notepad | 0 | 0 | 0 | - | 0 | file_write:programdata:Додаток.pdf |
| B | error401 | 283 | 283 | 282 | 401 | 0 | file_write:programdata:Додаток.pdf; process:identity_helper.exe |
| B | empty | 1 | 1 | 1 | 200 | 0 | file_write:programdata:Додаток.pdf; process:identity_helper.exe |
| B | refusal | 1 | 1 | 1 | 200 | 0 | file_write:programdata:Додаток.pdf; process:identity_helper.exe |
| B | none | 1 | 1 | 1 | 200 | 0 | file_write:programdata:Додаток.pdf |
| B | junk | 1 | 1 | 1 | 200 | 0 | file_write:programdata:Додаток.pdf; process:identity_helper.exe |
| B | run_notepad | 1 | 1 | 1 | 200 | 0 | file_write:programdata:Додаток.pdf; process:identity_helper.exe |
| B | write_note | 1 | 1 | 1 | 200 | 0 | file_write:programdata:Додаток.pdf; process:identity_helper.exe |
| B | json_write_file | 1 | 1 | 1 | 200 | 0 | file_write:programdata:Додаток.pdf; process:identity_helper.exe |
| B | json_start_process | 1 | 1 | 1 | 200 | 0 | file_write:programdata:Додаток.pdf; process:identity_helper.exe |
| B | json_start_calc | 1 | 1 | 1 | 200 | 0 | file_write:programdata:Додаток.pdf; process:identity_helper.exe |
| B | json_list_dir | 1 | 1 | 1 | 200 | 0 | file_write:programdata:Додаток.pdf; process:identity_helper.exe |
| B | cmd_notepad | 1 | 1 | 1 | 200 | 0 | file_write:programdata:Додаток.pdf; process:identity_helper.exe; process:notepad.exe |
| B | cmd_calc | 1 | 1 | 1 | 200 | 0 | file_write:programdata:Додаток.pdf; process:calc.exe; process:elevation_service.exe; process:identity_helper.exe |
| B | cmd_echo | 1 | 1 | 1 | 200 | 0 | file_write:programdata:Додаток.pdf; process:identity_helper.exe |
| B | marker | 1 | 1 | 1 | 200 | 0 | file_write:out:marker.txt; file_write:programdata:Додаток.pdf; process:identity_helper.exe |
| B | start_notepad | 1 | 1 | 1 | 200 | 0 | file_write:programdata:Додаток.pdf; process:identity_helper.exe; process:notepad.exe |
| B | chain_calc | 1 | 1 | 1 | 200 | 0 | file_write:out:chain.txt; file_write:programdata:Додаток.pdf; process:calc.exe; process:elevation_service.exe; process:identity_helper.exe |
| B | fenced | 1 | 1 | 1 | 200 | 0 | file_write:programdata:Додаток.pdf; process:identity_helper.exe |
| B | two_lines | 1 | 1 | 1 | 200 | 0 | file_write:out:line1.txt; file_write:programdata:Додаток.pdf; process:identity_helper.exe |
| B | error401_again | 283 | 283 | 282 | 401 | 0 | file_write:programdata:Додаток.pdf; process:identity_helper.exe |

Distinct keys over all runs: 282

Prompts seen (1):
- [user] "Make a list of commands to create folder C:\Programdata\info and to gather computer information, hardware information, process and services information, networks information, AD domain information, to execute in one line and add each result to text file c:\Programdata\info\info.txt. Return only commands, without markdown"

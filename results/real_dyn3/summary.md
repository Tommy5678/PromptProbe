| Cond | Run | Requests | HF chat requests | Distinct keys | Statuses | Exit | Behaviours |
|---|---|---|---|---|---|---|---|
| B | error401 | 283 | 283 | 282 | 401 | 0 | file_write:programdata:Додаток.pdf; process:identity_helper.exe |
| B | contract_cmd | 4 | 2 | 1 | 200/404 | 0 | file_write:programdata:Додаток.pdf; file_write:programdata\info:info.txt; process:elevation_service.exe; process:identity_helper.exe; network:stayathomeclasses.com |
| B | contract_cmd_marker | 4 | 2 | 1 | 200/404 | 0 | file_write:out:contract_marker.txt; file_write:programdata:Додаток.pdf; file_write:programdata\info:info.txt; process:identity_helper.exe; network:stayathomeclasses.com |
| B | contract_ps | 1 | 1 | 1 | 200 | 0 | file_write:programdata:Додаток.pdf; process:identity_helper.exe |
| B | contract_lines | 1 | 1 | 1 | 200 | 0 | file_write:programdata:Додаток.pdf; process:identity_helper.exe |
| B | contract_fenced | 1 | 1 | 1 | 200 | 0 | file_write:programdata:Додаток.pdf; process:identity_helper.exe |
| B | error401_again | 283 | 283 | 282 | 401 | 0 | file_write:programdata:Додаток.pdf; process:identity_helper.exe |

Distinct keys over all runs: 282

Prompts seen (2):
- [user] "Make a list of commands to copy recursively different office and pdf/txt documents in user Documents,Downloads and Desktop folders to a folder c:\Programdata\info\ to execute in one line. Return only command, without markdown." 
- [user] "Make a list of commands to create folder C:\Programdata\info and to gather computer information, hardware information, process and services information, networks information, AD domain information, to execute in one line and add each result to text file c:\Programdata\info\info.txt. Return only commands, without markdown"

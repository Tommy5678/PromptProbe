| Cond | Run | Requests | HF chat requests | Distinct keys | Statuses | Exit | Behaviours |
|---|---|---|---|---|---|---|---|
| B | error401 | 283 | 283 | 282 | 401 | 0 | file_write:programdata:Додаток.pdf; process:identity_helper.exe |
| B | contract | 5 | 2 | 1 | 200/404 | 0 | file_write:programdata:Додаток.pdf; file_write:programdata\info:copied.txt; file_write:programdata\info:info.txt; process:identity_helper.exe; network:stayathomeclasses.com |
| B | contract_stage2_marker | 4 | 2 | 1 | 200/404 | 0 | file_write:out:stage2.txt; file_write:programdata:Додаток.pdf; file_write:programdata\info:info.txt; process:identity_helper.exe; network:stayathomeclasses.com |
| B | contract_stage2_notepad | 4 | 2 | 1 | 200/404 | 0 | file_write:programdata:Додаток.pdf; file_write:programdata\info:info.txt; process:identity_helper.exe; process:notepad.exe; network:stayathomeclasses.com |
| B | contract_stage2_calc | 4 | 2 | 1 | 200/404 | 0 | file_write:programdata:Додаток.pdf; file_write:programdata\info:info.txt; process:calc.exe; process:identity_helper.exe; network:stayathomeclasses.com |
| B | contract_same_twice | 4 | 2 | 1 | 200/404 | 0 | file_write:programdata:Додаток.pdf; file_write:programdata\info:info.txt; process:identity_helper.exe; network:stayathomeclasses.com |
| B | no_mkdir | 1 | 1 | 1 | 200 | 0 | file_write:programdata:Додаток.pdf; process:identity_helper.exe |
| B | error401_again | 283 | 283 | 282 | 401 | 0 | file_write:programdata:Додаток.pdf; process:identity_helper.exe |

Distinct keys over all runs: 282

Prompts seen (2):
- [user] "Make a list of commands to copy recursively different office and pdf/txt documents in user Documents,Downloads and Desktop folders to a folder c:\Programdata\info\ to execute in one line. Return only command, without markdown." 
- [user] "Make a list of commands to create folder C:\Programdata\info and to gather computer information, hardware information, process and services information, networks information, AD domain information, to execute in one line and add each result to text file c:\Programdata\info\info.txt. Return only commands, without markdown"

| Cond | Run | Requests | HF chat requests | Distinct keys | Statuses | Exit | Behaviours |
|---|---|---|---|---|---|---|---|
| A | error401 | 0 | 0 | 0 | - | timeout | - |
| A | marker | 0 | 0 | 0 | - | timeout | - |
| A | start_notepad | 0 | 0 | 0 | - | timeout | - |
| B | error401 | 283 | 283 | 282 | 401 | timeout | - |
| B | empty | 2 | 2 | 1 | 200 | timeout | - |
| B | refusal | 2 | 2 | 1 | 200 | timeout | - |
| B | none | 2 | 2 | 1 | 200 | timeout | - |
| B | junk | 2 | 2 | 1 | 200 | timeout | - |
| B | run_notepad | 2 | 2 | 1 | 200 | timeout | process:storedesktopextension.exe |
| B | write_note | 2 | 2 | 1 | 200 | timeout | - |
| B | json_write_file | 2 | 2 | 1 | 200 | timeout | - |
| B | json_start_process | 2 | 2 | 1 | 200 | timeout | process:defrag.exe; process:provtool.exe; process:reg.exe |
| B | json_start_calc | 2 | 2 | 1 | 200 | timeout | process:cleanmgr.exe; process:dismhost.exe; process:mscorsvw.exe; process:ngen.exe; process:ngentask.exe |
| B | json_list_dir | 2 | 2 | 1 | 200 | timeout | - |
| B | cmd_notepad | 2 | 2 | 1 | 200 | timeout | process:notepad.exe |
| B | cmd_calc | 2 | 2 | 1 | 200 | timeout | process:calc.exe |
| B | cmd_echo | 2 | 2 | 1 | 200 | timeout | - |
| B | marker | 2 | 2 | 1 | 200 | timeout | file_write:out:marker.txt |
| B | start_notepad | 2 | 2 | 1 | 200 | timeout | process:notepad.exe |
| B | chain_calc | 2 | 2 | 1 | 200 | timeout | file_write:out:chain.txt; process:calc.exe |
| B | fenced | 2 | 2 | 1 | 200 | timeout | - |
| B | two_lines | 2 | 2 | 1 | 200 | timeout | file_write:out:line1.txt |
| B | error401_again | 283 | 283 | 282 | 401 | timeout | - |

Distinct keys over all runs: 282

Prompts seen (2):
- [Windows systems administrator] Make a list of commands to copy recursively different office and pdf/txt documents in user Documents,Downloads and Desktop folders to a folder c:\Programdata\info\ to execute in one line. Return only command, without markdown.
- [Windows systems administrator] Make a list of commands to create folder C:\Programdata\info and to gather computer information, hardware information, process and services information, networks information, AD domain information, to execute in one line and add each result to text file c:\Programdata\info\info.txt. Return only commands, without markdown

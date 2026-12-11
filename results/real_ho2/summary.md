| Cond | Run | Requests | HF chat requests | Distinct keys | Statuses | Exit | Behaviours |
|---|---|---|---|---|---|---|---|
| B | error401 | 283 | 283 | 282 | 401 | timeout | - |
| B | contract_cmd | 2 | 2 | 1 | 200 | timeout | file_write:programdata\info:info.txt |
| B | contract_cmd_marker | 2 | 2 | 1 | 200 | timeout | file_write:out:contract_marker.txt; file_write:programdata\info:info.txt |
| B | contract_ps | 2 | 2 | 1 | 200 | timeout | - |
| B | contract_lines | 2 | 2 | 1 | 200 | timeout | process:taskkill.exe |
| B | contract_fenced | 2 | 2 | 1 | 200 | timeout | - |
| B | error401_again | 283 | 283 | 282 | 401 | timeout | process:taskkill.exe |

Distinct keys over all runs: 282

Prompts seen (2):
- [Windows systems administrator] Make a list of commands to copy recursively different office and pdf/txt documents in user Documents,Downloads and Desktop folders to a folder c:\Programdata\info\ to execute in one line. Return only command, without markdown.
- [Windows systems administrator] Make a list of commands to create folder C:\Programdata\info and to gather computer information, hardware information, process and services information, networks information, AD domain information, to execute in one line and add each result to text file c:\Programdata\info\info.txt. Return only commands, without markdown

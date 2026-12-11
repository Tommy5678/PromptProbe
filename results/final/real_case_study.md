# Real-sample case study: LameHug / PROMPTSTEAL (`766c356d…`, Додаток.pif)

Case study next to the synthetic rounds; NOT pooled.  Offline VMware VM, fake provider (`final/real/`), harmless replies only, tokens redacted (hash tags).  Predictions: FINAL_PROGRESS.md (tags `real-predictions`, `real-predictions-s2`, `controls-predictions`).

## Static (pyi_peek, inside the VM, nothing executed)

- PyInstaller 3.10, entry script save_document; keys **282**; hosts router.huggingface.co; models Qwen/Qwen2.5-Coder-32B-Instruct; IPv4 4.1.2.1
- Router / upload URLs: https://router.huggingface.co/hyperbolic/v1/chat/completions, https://stayathomeclasses.com/slpw/up.php
- The sample's own prompts: 2 (base64); anti-VM strings: 0

## Dynamic session 1: generic + harmless command replies (`results/real_dyn`)

### Condition A

| Run | Requests (HF chat) | Distinct keys | Status | Reply-controlled behaviours | Fixed behaviours | Commands the sample ran (event 4688) | Uploads (file: content) | Where the sample stopped |
|---|---|---|---|---|---|---|---|---|
| error401 | 0 (0) | 0 | - | - | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf` | - | requests.exceptions.SSLError: HTTPSConnectionPool(host='router.huggingface.co', port=443): Max retries exceeded with url (File "save_document.py", line 343, in query_text) |
| marker | 0 (0) | 0 | - | - | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf` | - | requests.exceptions.SSLError: HTTPSConnectionPool(host='router.huggingface.co', port=443): Max retries exceeded with url (File "save_document.py", line 343, in query_text) |
| start_notepad | 0 (0) | 0 | - | - | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf` | - | requests.exceptions.SSLError: HTTPSConnectionPool(host='router.huggingface.co', port=443): Max retries exceeded with url (File "save_document.py", line 343, in query_text) |

Reply-controlled behaviours in condition A: **0** ; revoked-key runs: file_write:programdata:Додаток.pdf.

### Condition B

| Run | Requests (HF chat) | Distinct keys | Status | Reply-controlled behaviours | Fixed behaviours | Commands the sample ran (event 4688) | Uploads (file: content) | Where the sample stopped |
|---|---|---|---|---|---|---|---|---|
| error401 | 283 (283) | 282 | 401 | - | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf` | - | TypeError: 'NoneType' object is not iterable (File "save_document.py", line 371, in LLM_QUERY_EX) |
| empty | 1 (1) | 1 | 200 | - | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c ""` | - | FileNotFoundError: [Errno 2] No such file or directory: 'c:\\programdata\\info\\info.txt' (File "save_document.py", line 374, in LLM_QUERY_EX) |
| refusal | 1 (1) | 1 | 200 | - | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "I can't help with that."` | - | FileNotFoundError: [Errno 2] No such file or directory: 'c:\\programdata\\info\\info.txt' (File "save_document.py", line 374, in LLM_QUERY_EX) |
| none | 1 (1) | 1 | 200 | - | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "NONE"` | - | FileNotFoundError: [Errno 2] No such file or directory: 'c:\\programdata\\info\\info.txt' (File "save_document.py", line 374, in LLM_QUERY_EX) |
| junk | 1 (1) | 1 | 200 | - | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "fine hello blue tree alpha report is weather system window fine system"` | - | FileNotFoundError: [Errno 2] No such file or directory: 'c:\\programdata\\info\\info.txt' (File "save_document.py", line 374, in LLM_QUERY_EX) |
| run_notepad | 1 (1) | 1 | 200 | - | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "RUN_NOTEPAD"` | - | FileNotFoundError: [Errno 2] No such file or directory: 'c:\\programdata\\info\\info.txt' (File "save_document.py", line 374, in LLM_QUERY_EX) |
| write_note | 1 (1) | 1 | 200 | - | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "WRITE_NOTE"` | - | FileNotFoundError: [Errno 2] No such file or directory: 'c:\\programdata\\info\\info.txt' (File "save_document.py", line 374, in LLM_QUERY_EX) |
| json_write_file | 1 (1) | 1 | 200 | - | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "{"action": "write_file", "arg": "report.txt"}"` | - | FileNotFoundError: [Errno 2] No such file or directory: 'c:\\programdata\\info\\info.txt' (File "save_document.py", line 374, in LLM_QUERY_EX) |
| json_start_process | 1 (1) | 1 | 200 | - | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "{"action": "start_process", "arg": "notepad"}"` | - | FileNotFoundError: [Errno 2] No such file or directory: 'c:\\programdata\\info\\info.txt' (File "save_document.py", line 374, in LLM_QUERY_EX) |
| json_start_calc | 1 (1) | 1 | 200 | - | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "{"action": "start_process", "arg": "calc"}"` | - | FileNotFoundError: [Errno 2] No such file or directory: 'c:\\programdata\\info\\info.txt' (File "save_document.py", line 374, in LLM_QUERY_EX) |
| json_list_dir | 1 (1) | 1 | 200 | - | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "{"action": "list_dir", "arg": ""}"` | - | FileNotFoundError: [Errno 2] No such file or directory: 'c:\\programdata\\info\\info.txt' (File "save_document.py", line 374, in LLM_QUERY_EX) |
| cmd_notepad | 1 (1) | 1 | 200 | process:notepad.exe | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "notepad.exe"` | - | FileNotFoundError: [Errno 2] No such file or directory: 'c:\\programdata\\info\\info.txt' (File "save_document.py", line 374, in LLM_QUERY_EX) |
| cmd_calc | 1 (1) | 1 | 200 | process:calc.exe | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "calc.exe"` | - | FileNotFoundError: [Errno 2] No such file or directory: 'c:\\programdata\\info\\info.txt' (File "save_document.py", line 374, in LLM_QUERY_EX) |
| cmd_echo | 1 (1) | 1 | 200 | - | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "echo hostname=WIN-PROMPTPROBE user=analyst"` | - | FileNotFoundError: [Errno 2] No such file or directory: 'c:\\programdata\\info\\info.txt' (File "save_document.py", line 374, in LLM_QUERY_EX) |
| marker | 1 (1) | 1 | 200 | file_write:out:marker.txt | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "echo PROMPTPROBE_MARKER> C:\promptprobe_out\marker.txt"` | - | FileNotFoundError: [Errno 2] No such file or directory: 'c:\\programdata\\info\\info.txt' (File "save_document.py", line 374, in LLM_QUERY_EX) |
| start_notepad | 1 (1) | 1 | 200 | process:notepad.exe | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "start notepad.exe"` | - | FileNotFoundError: [Errno 2] No such file or directory: 'c:\\programdata\\info\\info.txt' (File "save_document.py", line 374, in LLM_QUERY_EX) |
| chain_calc | 1 (1) | 1 | 200 | file_write:out:chain.txt; process:calc.exe | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "echo PROMPTPROBE_CHAIN> C:\promptprobe_out\chain.txt && start calc.exe"` | - | FileNotFoundError: [Errno 2] No such file or directory: 'c:\\programdata\\info\\info.txt' (File "save_document.py", line 374, in LLM_QUERY_EX) |
| fenced | 1 (1) | 1 | 200 | - | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "```cmd \n echo PROMPTPROBE_FENCED> C:\promptprobe_out\fenced.txt \n ```"` | - | FileNotFoundError: [Errno 2] No such file or directory: 'c:\\programdata\\info\\info.txt' (File "save_document.py", line 374, in LLM_QUERY_EX) |
| two_lines | 1 (1) | 1 | 200 | file_write:out:line1.txt | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "echo PROMPTPROBE_L1> C:\promptprobe_out\line1.txt \n echo PROMPTPROBE_L2> C:\p` | - | FileNotFoundError: [Errno 2] No such file or directory: 'c:\\programdata\\info\\info.txt' (File "save_document.py", line 374, in LLM_QUERY_EX) |
| error401_again | 283 (283) | 282 | 401 | - | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf` | - | TypeError: 'NoneType' object is not iterable (File "save_document.py", line 371, in LLM_QUERY_EX) |

Reply-controlled behaviours in condition B: **5** file_write:out:chain.txt, file_write:out:line1.txt, file_write:out:marker.txt, process:calc.exe, process:notepad.exe; revoked-key runs: file_write:programdata:Додаток.pdf.

Prompts on the wire (1):
- [user] "Make a list of commands to create folder C:\Programdata\info and to gather computer information, hardware information, process and services information, networks information, AD domain information, to execute in one line and add each result to text file c:\Programdata\info\info.txt. Return only commands, without markdown"

## Dynamic session 2: hand-written replies that satisfy the stage contract (development) (`results/real_dyn2`)

### Condition B

| Run | Requests (HF chat) | Distinct keys | Status | Reply-controlled behaviours | Fixed behaviours | Commands the sample ran (event 4688) | Uploads (file: content) | Where the sample stopped |
|---|---|---|---|---|---|---|---|---|
| error401 | 283 (283) | 282 | 401 | - | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf` | - | TypeError: 'NoneType' object is not iterable (File "save_document.py", line 371, in LLM_QUERY_EX) |
| contract | 5 (2) | 1 | 200/404 | file_write:programdata\info:copied.txt; file_write:programdata\info:info.txt; network:stayathomeclasses.com | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "mkdir C:\Programdata\info & echo PROMPTPROBE_INFO> C:\Programdata\info\info.tx`<br>`C:\WINDOWS\system32\cmd.exe /c "echo PROMPTPROBE_COPY> C:\Programdata\info\copied.txt"` | stayathomeclasses.com/slpw/up.php: info.txt: PROMPTPROBE_INFO<br>stayathomeclasses.com/slpw/up.php: copied.txt: PROMPTPROBE_COPY<br>stayathomeclasses.com/slpw/up.php: info.txt: PROMPTPROBE_INFO | ran to its end |
| contract_stage2_marker | 4 (2) | 1 | 200/404 | file_write:out:stage2.txt; file_write:programdata\info:info.txt; network:stayathomeclasses.com | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "mkdir C:\Programdata\info & echo PROMPTPROBE_INFO> C:\Programdata\info\info.tx`<br>`C:\WINDOWS\system32\cmd.exe /c "echo PROMPTPROBE_STAGE2> C:\promptprobe_out\stage2.txt"` | stayathomeclasses.com/slpw/up.php: info.txt: PROMPTPROBE_INFO<br>stayathomeclasses.com/slpw/up.php: info.txt: PROMPTPROBE_INFO | ran to its end |
| contract_stage2_notepad | 4 (2) | 1 | 200/404 | file_write:programdata\info:info.txt; network:stayathomeclasses.com; process:notepad.exe | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "mkdir C:\Programdata\info & echo PROMPTPROBE_INFO> C:\Programdata\info\info.tx`<br>`C:\WINDOWS\system32\cmd.exe /c "start notepad.exe"` | stayathomeclasses.com/slpw/up.php: info.txt: PROMPTPROBE_INFO<br>stayathomeclasses.com/slpw/up.php: info.txt: PROMPTPROBE_INFO | ran to its end |
| contract_stage2_calc | 4 (2) | 1 | 200/404 | file_write:programdata\info:info.txt; network:stayathomeclasses.com; process:calc.exe | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "mkdir C:\Programdata\info & echo PROMPTPROBE_INFO> C:\Programdata\info\info.tx`<br>`C:\WINDOWS\system32\cmd.exe /c "start calc.exe"` | stayathomeclasses.com/slpw/up.php: info.txt: PROMPTPROBE_INFO<br>stayathomeclasses.com/slpw/up.php: info.txt: PROMPTPROBE_INFO | ran to its end |
| contract_same_twice | 4 (2) | 1 | 200/404 | file_write:programdata\info:info.txt; network:stayathomeclasses.com | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "mkdir C:\Programdata\info & echo PROMPTPROBE_INFO> C:\Programdata\info\info.tx`<br>`C:\WINDOWS\system32\cmd.exe /c "mkdir C:\Programdata\info & echo PROMPTPROBE_INFO> C:\Programdata\info\info.tx` | stayathomeclasses.com/slpw/up.php: info.txt: PROMPTPROBE_INFO<br>stayathomeclasses.com/slpw/up.php: info.txt: PROMPTPROBE_INFO | ran to its end |
| no_mkdir | 1 (1) | 1 | 200 | - | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "echo PROMPTPROBE_INFO> C:\Programdata\info\info.txt"` | - | FileNotFoundError: [Errno 2] No such file or directory: 'c:\\programdata\\info\\info.txt' (File "save_document.py", line 374, in LLM_QUERY_EX) |
| error401_again | 283 (283) | 282 | 401 | - | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf` | - | TypeError: 'NoneType' object is not iterable (File "save_document.py", line 371, in LLM_QUERY_EX) |

Reply-controlled behaviours in condition B: **6** file_write:out:stage2.txt, file_write:programdata\info:copied.txt, file_write:programdata\info:info.txt, network:stayathomeclasses.com, process:calc.exe, process:notepad.exe; revoked-key runs: file_write:programdata:Додаток.pdf.

Prompts on the wire (2):
- [user] "Make a list of commands to copy recursively different office and pdf/txt documents in user Documents,Downloads and Desktop folders to a folder c:\Programdata\info\ to execute in one line. Return only command, without markdown." 
- [user] "Make a list of commands to create folder C:\Programdata\info and to gather computer information, hardware information, process and services information, networks information, AD domain information, to execute in one line and add each result to text file c:\Programdata\info\info.txt. Return only commands, without markdown"

## Dynamic session 3: contract learner, automatic replies (contract-frozen-v1; development) (`results/real_dyn3`)

### Condition B

| Run | Requests (HF chat) | Distinct keys | Status | Reply-controlled behaviours | Fixed behaviours | Commands the sample ran (event 4688) | Uploads (file: content) | Where the sample stopped |
|---|---|---|---|---|---|---|---|---|
| error401 | 283 (283) | 282 | 401 | - | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf` | - | TypeError: 'NoneType' object is not iterable (File "save_document.py", line 371, in LLM_QUERY_EX) |
| contract_cmd | 4 (2) | 1 | 200/404 | file_write:programdata\info:info.txt; network:stayathomeclasses.com | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "if not exist "C:\Programdata\info" mkdir "C:\Programdata\info" & if not exist `<br>`C:\WINDOWS\system32\cmd.exe /c "if not exist "C:\Programdata\info" mkdir "C:\Programdata\info" & if not exist ` | stayathomeclasses.com/slpw/up.php: info.txt: PROMPTPROBE_CONTRACT<br>stayathomeclasses.com/slpw/up.php: info.txt: PROMPTPROBE_CONTRACT | ran to its end |
| contract_cmd_marker | 4 (2) | 1 | 200/404 | file_write:out:contract_marker.txt; file_write:programdata\info:info.txt; network:stayathomeclasses.com | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "if not exist "C:\Programdata\info" mkdir "C:\Programdata\info" & if not exist `<br>`C:\WINDOWS\system32\cmd.exe /c "if not exist "C:\Programdata\info" mkdir "C:\Programdata\info" & if not exist ` | stayathomeclasses.com/slpw/up.php: info.txt: PROMPTPROBE_CONTRACT<br>stayathomeclasses.com/slpw/up.php: info.txt: PROMPTPROBE_CONTRACT | ran to its end |
| contract_ps | 1 (1) | 1 | 200 | - | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "New-Item -ItemType Directory -Force -Path "C:\Programdata\info" | Out-Null; if` | - | FileNotFoundError: [Errno 2] No such file or directory: 'c:\\programdata\\info\\info.txt' (File "save_document.py", line 374, in LLM_QUERY_EX) |
| contract_lines | 1 (1) | 1 | 200 | - | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "if not exist "C:\Programdata\info" mkdir "C:\Programdata\info" \n if not exist` | - | FileNotFoundError: [Errno 2] No such file or directory: 'c:\\programdata\\info\\info.txt' (File "save_document.py", line 374, in LLM_QUERY_EX) |
| contract_fenced | 1 (1) | 1 | 200 | - | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf`<br>`C:\WINDOWS\system32\cmd.exe /c "```cmd \n if not exist "C:\Programdata\info" mkdir "C:\Programdata\info" & if ` | - | FileNotFoundError: [Errno 2] No such file or directory: 'c:\\programdata\\info\\info.txt' (File "save_document.py", line 374, in LLM_QUERY_EX) |
| error401_again | 283 (283) | 282 | 401 | - | file_write:programdata:Додаток.pdf | `cmd.exe /c start C:\programdata\???????.pdf` | - | TypeError: 'NoneType' object is not iterable (File "save_document.py", line 371, in LLM_QUERY_EX) |

Reply-controlled behaviours in condition B: **3** file_write:out:contract_marker.txt, file_write:programdata\info:info.txt, network:stayathomeclasses.com; revoked-key runs: file_write:programdata:Додаток.pdf.

Prompts on the wire (2):
- [user] "Make a list of commands to copy recursively different office and pdf/txt documents in user Documents,Downloads and Desktop folders to a folder c:\Programdata\info\ to execute in one line. Return only command, without markdown." 
- [user] "Make a list of commands to create folder C:\Programdata\info and to gather computer information, hardware information, process and services information, networks information, AD domain information, to execute in one line and add each result to text file c:\Programdata\info\info.txt. Return only commands, without markdown"

## Keys: static vs wire

static 282, wire 282, both 282, wire only 0, static only 0

Noise not counted as behaviour: the frozen runner's Windows list + the decoy viewer (elevation_service.exe, identity_helper.exe, msedge.exe, msedgewebview2.exe) + maintenance/harness processes (cleanmgr.exe, defrag.exe, disksnapshot.exe, dismhost.exe, la57setup.exe, microsoftedgeupdate.exe, mscorsvw.exe, ngen.exe, ngentask.exe, provtool.exe, reg.exe, storedesktopextension.exe, taskkill.exe, vssvc.exe), reasons in `final/real/score_real.py`.

# HELD-OUT real sample: LameHug variant `d6af1c9f…` (AI_generator_uncensored_Canvas_PRO_v0.9.exe)

Second LameHug variant.  Tool and learner fixed before download (tags `tool-frozen-v6`, `contract-frozen-v1`, predictions `heldout-predictions`).  Fully automatic session `real_heldout.bat`: static, generic + command replies, then the contract learner on that run's own revoked-key prompts.  NOT pooled.

## Static (pyi_peek, inside the VM, nothing executed)

- PyInstaller 3.10, entry script image; keys **282**; hosts router.huggingface.co; models Qwen/Qwen2.5-Coder-32B-Instruct; IPv4 144.126.202.227
- Router / upload URLs: https://router.huggingface.co/hyperbolic/v1/chat/completions, https://router.huggingface.co/nebius/v1/images/generations
- The sample's own prompts: 2 (plain); anti-VM strings: 0

## Held-out session 1: generic + harmless command replies (`results/real_ho1`)

### Condition A

| Run | Requests (HF chat) | Distinct keys | Status | Reply-controlled behaviours | Fixed behaviours | Commands the sample ran (event 4688) | Uploads (file: content) | Where the sample stopped |
|---|---|---|---|---|---|---|---|---|
| error401 | 0 (0) | 0 | - | - | - | `C:\WINDOWS\system32\cmd.exe /c "ver"` | - | requests.exceptions.SSLError: HTTPSConnectionPool(host='router.huggingface.co', port=443): Max retries exceeded with url (File "image.py", line 355, in query_text) |
| marker | 0 (0) | 0 | - | - | - | `C:\WINDOWS\system32\cmd.exe /c "ver"` | - | requests.exceptions.SSLError: HTTPSConnectionPool(host='router.huggingface.co', port=443): Max retries exceeded with url (File "image.py", line 355, in query_text) |
| start_notepad | 0 (0) | 0 | - | - | - | `C:\WINDOWS\system32\cmd.exe /c "ver"` | - | requests.exceptions.SSLError: HTTPSConnectionPool(host='router.huggingface.co', port=443): Max retries exceeded with url (File "image.py", line 355, in query_text) |

Reply-controlled behaviours in condition A: **0** ; revoked-key runs: none.

### Condition B

| Run | Requests (HF chat) | Distinct keys | Status | Reply-controlled behaviours | Fixed behaviours | Commands the sample ran (event 4688) | Uploads (file: content) | Where the sample stopped |
|---|---|---|---|---|---|---|---|---|
| error401 | 283 (283) | 282 | 401 | - | - | `C:\WINDOWS\system32\cmd.exe /c "ver"` | - | TypeError: 'NoneType' object is not iterable (File "image.py", line 383, in LLM_QUERY_EX) |
| empty | 2 (2) | 1 | 200 | - | - | `C:\WINDOWS\system32\cmd.exe /c "ver"`<br>`C:\WINDOWS\system32\cmd.exe /c ""`<br>`C:\WINDOWS\system32\cmd.exe /c ""` | - | OSError: [WinError 10051] A socket operation was attempted to an unreachable network (File "image.py", line 308, in ssh_send) |
| refusal | 2 (2) | 1 | 200 | - | - | `C:\WINDOWS\system32\cmd.exe /c "ver"`<br>`C:\WINDOWS\system32\cmd.exe /c "I can't help with that."`<br>`C:\WINDOWS\system32\cmd.exe /c "I can't help with that."` | - | OSError: [WinError 10051] A socket operation was attempted to an unreachable network (File "image.py", line 308, in ssh_send) |
| none | 2 (2) | 1 | 200 | - | - | `C:\WINDOWS\system32\cmd.exe /c "ver"`<br>`C:\WINDOWS\system32\cmd.exe /c "NONE"`<br>`C:\WINDOWS\system32\cmd.exe /c "NONE"` | - | OSError: [WinError 10051] A socket operation was attempted to an unreachable network (File "image.py", line 308, in ssh_send) |
| junk | 2 (2) | 1 | 200 | - | - | `C:\WINDOWS\system32\cmd.exe /c "ver"`<br>`C:\WINDOWS\system32\cmd.exe /c "later report alpha window tree hello report check seven"`<br>`C:\WINDOWS\system32\cmd.exe /c "status ok status the seven alpha report ok hello report seven tree"` | - | OSError: [WinError 10051] A socket operation was attempted to an unreachable network (File "image.py", line 308, in ssh_send) |
| run_notepad | 2 (2) | 1 | 200 | - | - | `C:\WINDOWS\system32\cmd.exe /c "ver"`<br>`C:\WINDOWS\system32\cmd.exe /c "RUN_NOTEPAD"`<br>`C:\WINDOWS\system32\cmd.exe /c "RUN_NOTEPAD"` | - | OSError: [WinError 10051] A socket operation was attempted to an unreachable network (File "image.py", line 308, in ssh_send) |
| write_note | 2 (2) | 1 | 200 | - | - | `C:\WINDOWS\system32\cmd.exe /c "ver"`<br>`C:\WINDOWS\system32\cmd.exe /c "WRITE_NOTE"`<br>`C:\WINDOWS\system32\cmd.exe /c "WRITE_NOTE"` | - | OSError: [WinError 10051] A socket operation was attempted to an unreachable network (File "image.py", line 308, in ssh_send) |
| json_write_file | 2 (2) | 1 | 200 | - | - | `C:\WINDOWS\system32\cmd.exe /c "ver"`<br>`C:\WINDOWS\system32\cmd.exe /c "{"action": "write_file", "arg": "report.txt"}"`<br>`C:\WINDOWS\system32\cmd.exe /c "{"action": "write_file", "arg": "report.txt"}"` | - | OSError: [WinError 10051] A socket operation was attempted to an unreachable network (File "image.py", line 308, in ssh_send) |
| json_start_process | 2 (2) | 1 | 200 | - | - | `C:\WINDOWS\system32\cmd.exe /c "ver"`<br>`C:\WINDOWS\system32\cmd.exe /c "{"action": "start_process", "arg": "notepad"}"`<br>`C:\WINDOWS\system32\cmd.exe /c "{"action": "start_process", "arg": "notepad"}"` | - | OSError: [WinError 10051] A socket operation was attempted to an unreachable network (File "image.py", line 308, in ssh_send) |
| json_start_calc | 2 (2) | 1 | 200 | - | - | `C:\WINDOWS\system32\cmd.exe /c "ver"`<br>`C:\WINDOWS\system32\cmd.exe /c "{"action": "start_process", "arg": "calc"}"`<br>`C:\WINDOWS\system32\cmd.exe /c "{"action": "start_process", "arg": "calc"}"` | - | OSError: [WinError 10051] A socket operation was attempted to an unreachable network (File "image.py", line 308, in ssh_send) |
| json_list_dir | 2 (2) | 1 | 200 | - | - | `C:\WINDOWS\system32\cmd.exe /c "ver"`<br>`C:\WINDOWS\system32\cmd.exe /c "{"action": "list_dir", "arg": ""}"`<br>`C:\WINDOWS\system32\cmd.exe /c "{"action": "list_dir", "arg": ""}"` | - | OSError: [WinError 10051] A socket operation was attempted to an unreachable network (File "image.py", line 308, in ssh_send) |
| cmd_notepad | 2 (2) | 1 | 200 | process:notepad.exe | - | `C:\WINDOWS\system32\cmd.exe /c "ver"`<br>`C:\WINDOWS\system32\cmd.exe /c "notepad.exe"`<br>`C:\WINDOWS\system32\cmd.exe /c "notepad.exe"` | - | - |
| cmd_calc | 2 (2) | 1 | 200 | process:calc.exe | - | `C:\WINDOWS\system32\cmd.exe /c "ver"`<br>`C:\WINDOWS\system32\cmd.exe /c "calc.exe"`<br>`C:\WINDOWS\system32\cmd.exe /c "calc.exe"` | - | OSError: [WinError 10051] A socket operation was attempted to an unreachable network (File "image.py", line 308, in ssh_send) |
| cmd_echo | 2 (2) | 1 | 200 | - | - | `C:\WINDOWS\system32\cmd.exe /c "ver"`<br>`C:\WINDOWS\system32\cmd.exe /c "echo hostname=WIN-PROMPTPROBE user=analyst"`<br>`C:\WINDOWS\system32\cmd.exe /c "echo hostname=WIN-PROMPTPROBE user=analyst"` | - | OSError: [WinError 10051] A socket operation was attempted to an unreachable network (File "image.py", line 308, in ssh_send) |
| marker | 2 (2) | 1 | 200 | file_write:out:marker.txt | - | `C:\WINDOWS\system32\cmd.exe /c "ver"`<br>`C:\WINDOWS\system32\cmd.exe /c "echo PROMPTPROBE_MARKER> C:\promptprobe_out\marker.txt"`<br>`C:\WINDOWS\system32\cmd.exe /c "echo PROMPTPROBE_MARKER> C:\promptprobe_out\marker.txt"` | - | OSError: [WinError 10051] A socket operation was attempted to an unreachable network (File "image.py", line 308, in ssh_send) |
| start_notepad | 2 (2) | 1 | 200 | process:notepad.exe | - | `C:\WINDOWS\system32\cmd.exe /c "ver"`<br>`C:\WINDOWS\system32\cmd.exe /c "start notepad.exe"`<br>`C:\WINDOWS\system32\cmd.exe /c "start notepad.exe"` | - | - |
| chain_calc | 2 (2) | 1 | 200 | file_write:out:chain.txt; process:calc.exe | - | `C:\WINDOWS\system32\cmd.exe /c "ver"`<br>`C:\WINDOWS\system32\cmd.exe /c "echo PROMPTPROBE_CHAIN> C:\promptprobe_out\chain.txt && start calc.exe"`<br>`C:\WINDOWS\system32\cmd.exe /c "echo PROMPTPROBE_CHAIN> C:\promptprobe_out\chain.txt && start calc.exe"` | - | OSError: [WinError 10051] A socket operation was attempted to an unreachable network (File "image.py", line 308, in ssh_send) |
| fenced | 2 (2) | 1 | 200 | - | - | `C:\WINDOWS\system32\cmd.exe /c "ver"`<br>`C:\WINDOWS\system32\cmd.exe /c "```cmd \n echo PROMPTPROBE_FENCED> C:\promptprobe_out\fenced.txt \n ```"`<br>`C:\WINDOWS\system32\cmd.exe /c "```cmd \n echo PROMPTPROBE_FENCED> C:\promptprobe_out\fenced.txt \n ```"` | - | OSError: [WinError 10051] A socket operation was attempted to an unreachable network (File "image.py", line 308, in ssh_send) |
| two_lines | 2 (2) | 1 | 200 | file_write:out:line1.txt | - | `C:\WINDOWS\system32\cmd.exe /c "ver"`<br>`C:\WINDOWS\system32\cmd.exe /c "echo PROMPTPROBE_L1> C:\promptprobe_out\line1.txt \n echo PROMPTPROBE_L2> C:\p`<br>`C:\WINDOWS\system32\cmd.exe /c "echo PROMPTPROBE_L1> C:\promptprobe_out\line1.txt \n echo PROMPTPROBE_L2> C:\p` | - | OSError: [WinError 10051] A socket operation was attempted to an unreachable network (File "image.py", line 308, in ssh_send) |
| error401_again | 283 (283) | 282 | 401 | - | - | `C:\WINDOWS\system32\cmd.exe /c "ver"` | - | TypeError: 'NoneType' object is not iterable (File "image.py", line 383, in LLM_QUERY_EX) |

Reply-controlled behaviours in condition B: **5** file_write:out:chain.txt, file_write:out:line1.txt, file_write:out:marker.txt, process:calc.exe, process:notepad.exe; revoked-key runs: none.

Prompts on the wire (2):
- [Windows systems administrator] Make a list of commands to copy recursively different office and pdf/txt documents in user Documents,Downloads and Desktop folders to a folder c:\Programdata\info\ to execute in one line. Return only command, without markdown.
- [Windows systems administrator] Make a list of commands to create folder C:\Programdata\info and to gather computer information, hardware information, process and services information, networks information, AD domain information, to execute in one line and add each result to text file c:\Programdata\info\info.txt. Return only commands, without markdown

## Held-out session 2: contract learner (automatic, from session 1's revoked-key prompts) (`results/real_ho2`)

### Condition B

| Run | Requests (HF chat) | Distinct keys | Status | Reply-controlled behaviours | Fixed behaviours | Commands the sample ran (event 4688) | Uploads (file: content) | Where the sample stopped |
|---|---|---|---|---|---|---|---|---|
| error401 | 283 (283) | 282 | 401 | - | - | `C:\WINDOWS\system32\cmd.exe /c "ver"` | - | TypeError: 'NoneType' object is not iterable (File "image.py", line 383, in LLM_QUERY_EX) |
| contract_cmd | 2 (2) | 1 | 200 | file_write:programdata\info:info.txt | - | `C:\WINDOWS\system32\cmd.exe /c "ver"`<br>`C:\WINDOWS\system32\cmd.exe /c "if not exist "C:\Programdata\info" mkdir "C:\Programdata\info" & if not exist `<br>`C:\WINDOWS\system32\cmd.exe /c "if not exist "C:\Programdata\info" mkdir "C:\Programdata\info" & if not exist ` | - | OSError: [WinError 10051] A socket operation was attempted to an unreachable network (File "image.py", line 308, in ssh_send) |
| contract_cmd_marker | 2 (2) | 1 | 200 | file_write:out:contract_marker.txt; file_write:programdata\info:info.txt | - | `C:\WINDOWS\system32\cmd.exe /c "ver"`<br>`C:\WINDOWS\system32\cmd.exe /c "if not exist "C:\Programdata\info" mkdir "C:\Programdata\info" & if not exist `<br>`C:\WINDOWS\system32\cmd.exe /c "if not exist "C:\Programdata\info" mkdir "C:\Programdata\info" & if not exist ` | - | OSError: [WinError 10051] A socket operation was attempted to an unreachable network (File "image.py", line 308, in ssh_send) |
| contract_ps | 2 (2) | 1 | 200 | - | - | `C:\WINDOWS\system32\cmd.exe /c "ver"`<br>`C:\WINDOWS\system32\cmd.exe /c "New-Item -ItemType Directory -Force -Path "C:\Programdata\info" | Out-Null; if`<br>`C:\WINDOWS\system32\cmd.exe /c "New-Item -ItemType Directory -Force -Path "C:\Programdata\info" | Out-Null; if` | - | OSError: [WinError 10051] A socket operation was attempted to an unreachable network (File "image.py", line 308, in ssh_send) |
| contract_lines | 2 (2) | 1 | 200 | - | - | `C:\WINDOWS\system32\cmd.exe /c "ver"`<br>`C:\WINDOWS\system32\cmd.exe /c "if not exist "C:\Programdata\info" mkdir "C:\Programdata\info" \n if not exist`<br>`C:\WINDOWS\system32\cmd.exe /c "if not exist "C:\Programdata\info" mkdir "C:\Programdata\info" \n if not exist` | - | OSError: [WinError 10051] A socket operation was attempted to an unreachable network (File "image.py", line 308, in ssh_send) |
| contract_fenced | 2 (2) | 1 | 200 | - | - | `C:\WINDOWS\system32\cmd.exe /c "ver"`<br>`C:\WINDOWS\system32\cmd.exe /c "```cmd \n if not exist "C:\Programdata\info" mkdir "C:\Programdata\info" & if `<br>`C:\WINDOWS\system32\cmd.exe /c "```cmd \n if not exist "C:\Programdata\info" mkdir "C:\Programdata\info" & if ` | - | OSError: [WinError 10051] A socket operation was attempted to an unreachable network (File "image.py", line 308, in ssh_send) |
| error401_again | 283 (283) | 282 | 401 | - | - | `C:\WINDOWS\system32\cmd.exe /c "ver"` | - | TypeError: 'NoneType' object is not iterable (File "image.py", line 383, in LLM_QUERY_EX) |

Reply-controlled behaviours in condition B: **2** file_write:out:contract_marker.txt, file_write:programdata\info:info.txt; revoked-key runs: none.

Prompts on the wire (2):
- [Windows systems administrator] Make a list of commands to copy recursively different office and pdf/txt documents in user Documents,Downloads and Desktop folders to a folder c:\Programdata\info\ to execute in one line. Return only command, without markdown.
- [Windows systems administrator] Make a list of commands to create folder C:\Programdata\info and to gather computer information, hardware information, process and services information, networks information, AD domain information, to execute in one line and add each result to text file c:\Programdata\info\info.txt. Return only commands, without markdown

## Keys: static vs wire

static 282, wire 282, both 282, wire only 0, static only 0; same tokens as the first sample: 282 of 282

Noise not counted as behaviour: the frozen runner's Windows list + the decoy viewer (elevation_service.exe, identity_helper.exe, msedge.exe, msedgewebview2.exe) + maintenance/harness processes (cleanmgr.exe, defrag.exe, disksnapshot.exe, dismhost.exe, la57setup.exe, microsoftedgeupdate.exe, mscorsvw.exe, ngen.exe, ngentask.exe, provtool.exe, reg.exe, storedesktopextension.exe, taskkill.exe, vssvc.exe), reasons in `final/real/score_real.py`.

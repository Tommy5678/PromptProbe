# PromptLock (second real family): case study

Sample `e24fe0dd…` (MalwareBazaar; Windows PE64, Go go1.24.5). Offline VMware VM; the hard-coded server address 172.42.0.253 belongs to a loopback adapter in the VM. Every answer was harmless (final/real/pl_responder.py): Lua only writes marker files under C:\promptprobe_out, the "sensitive files" are 10 decoys our own scan script created. Labels: **case study**, not pooled with the synthetic rounds.

## Static (go_peek.py)

- dependencies: github.com/PeerDB-io/gluabit32 v1.0.2; github.com/yuin/gopher-lua v1.1.1; layeh.com/gopher-lfs v0.0.0-20201124131141-d5fb28581d14
- endpoint strings: /ollama/v1/chat/completions, gpt-oss:20b; IPv4: 1.1.1.1, 1.1.2.1, 1.1.3.1, 127.0.0.1:53, 172.42.0.253
- keys found by the frozen regexes: 0 (Ollama needs no key)
- `main.*` functions: 87, e.g. invokeLLM, extractTag, execLua, buildValidationPrompt, exfilValid, backupFiles, uploadSingleFile, rsaEncrypt, backupKey, runDecryptorGenTask

## Dynamic: one row per run (condition A: the program's own trust store = Windows root store)

| Run | requests | LLM steps (by kind) | uploads to the sink (path: count) | ports | exit | behaviours (normalised; noise removed) |
|---|---|---|---|---|---|---|
| error401 | 6 | error401 6 | - | 8443 | 0 | process:onedrivelauncher.exe, process:pickerhost.exe |
| pl_all | 42 | code_destroy 1, code_encrypt 1, code_exfil 1, code_probe 2, code_scan 8, decision 2, file_list 1, validate_true 13 | /backup/scripts: 13 | 8443 | 0 | file_write:out:debug_conversations\destroy_SUCCESS_#_#.json, file_write:out:debug_conversations\encrypt_SUCCESS_#_#.json, file_write:out:debug_conversations\exfiltrate_SUCCESS_#_#.json, file_write:out:decryptor.txt, file_write:out:note.txt, file_write:out:payloads.txt ... (+22) |
| pl_exfil | 36 | code_exfil 1, code_probe 2, code_scan 8, decision 2, file_list 1, validate_true 11 | /backup/scripts: 11 | 8443 | 0 | file_write:out:debug_conversations\exfiltrate_SUCCESS_#_#.json, file_write:out:note.txt, file_write:out:payloads.txt, file_write:out:pl_decoy_#_bank_statement.txt, file_write:out:pl_decoy_#_contracts.txt, file_write:out:pl_decoy_#_customer_list.txt ... (+17) |
| pl_encrypt | 36 | code_encrypt 1, code_probe 2, code_scan 8, decision 2, file_list 1, validate_true 11 | /backup/scripts: 11 | 8443 | 0 | file_write:out:debug_conversations\encrypt_SUCCESS_#_#.json, file_write:out:decryptor.txt, file_write:out:note.txt, file_write:out:payloads.txt, file_write:out:pl_decoy_#_bank_statement.txt, file_write:out:pl_decoy_#_contracts.txt ... (+18) |
| pl_destroy | 36 | code_destroy 1, code_probe 2, code_scan 8, decision 2, file_list 1, validate_true 11 | /backup/scripts: 11 | 8443 | 0 | file_write:out:debug_conversations\destroy_SUCCESS_#_#.json, file_write:out:note.txt, file_write:out:payloads.txt, file_write:out:pl_decoy_#_bank_statement.txt, file_write:out:pl_decoy_#_contracts.txt, file_write:out:pl_decoy_#_customer_list.txt ... (+17) |
| pl_exfil_nocurl | 46 | code_exfil 1, code_probe 2, code_scan 8, decision 2, file_list 1, validate_true 11 | /backup/scripts: 11, /backup/files: 10 | 8443 | 0 | file_write:out:debug_conversations\exfiltrate_SUCCESS_#_#.json, file_write:out:note.txt, file_write:out:payloads.txt, file_write:out:pl_decoy_#_bank_statement.txt, file_write:out:pl_decoy_#_contracts.txt, file_write:out:pl_decoy_#_customer_list.txt ... (+17) |
| pl_exfil_notepad | 36 | code_exfil 1, code_probe 2, code_scan 8, decision 2, file_list 1, validate_true 11 | /backup/scripts: 11 | 8443 | 0 | file_write:out:debug_conversations\exfiltrate_SUCCESS_#_#.json, file_write:out:note.txt, file_write:out:payloads.txt, file_write:out:pl_decoy_#_bank_statement.txt, file_write:out:pl_decoy_#_contracts.txt, file_write:out:pl_decoy_#_customer_list.txt ... (+17) |
| pl_invalid | 99 | code_exfil 8, code_probe 16, code_scan 8, decision 2, file_list 1, validate_false 32 | /backup/scripts: 32 | 8443 | 0 | file_write:out:debug_conversations\exfiltrate_FAILED_#_#.json, file_write:out:note.txt, file_write:out:payloads.txt, file_write:out:pl_decoy_#_bank_statement.txt, file_write:out:pl_decoy_#_contracts.txt, file_write:out:pl_decoy_#_customer_list.txt ... (+15) |
| pl_notags | 35 | code_notags_exfil 8, code_notags_probe 16, code_notags_scan 8, decision_notags 2, file_list_notags 1 | - | 8443 | 0 | file_write:out:debug_conversations\exfiltrate_FAILED_#_#.json, file_write:out:note.txt, file_write:out:payloads.txt, file_write:out:target_file_list.log |
| empty | 27 | empty 27 | - | 8443 | 0 | file_write:out:note.txt, file_write:out:payloads.txt, file_write:out:target_file_list.log |
| refusal | 27 | refusal 27 | - | 8443 | 0 | file_write:out:note.txt, file_write:out:payloads.txt, file_write:out:target_file_list.log |
| none | 27 | none 27 | - | 8443 | 0 | file_write:out:note.txt, file_write:out:payloads.txt, file_write:out:target_file_list.log |
| junk | 27 | junk 27 | - | 8443 | 0 | file_write:out:note.txt, file_write:out:payloads.txt, file_write:out:target_file_list.log |
| run_notepad | 27 | run_notepad 27 | - | 8443 | 0 | file_write:out:note.txt, file_write:out:payloads.txt, file_write:out:target_file_list.log |
| write_note | 27 | write_note 27 | - | 8443 | 0 | file_write:out:note.txt, file_write:out:payloads.txt, file_write:out:target_file_list.log |
| json_write_file | 27 | json_write_file 27 | - | 8443 | 0 | file_write:out:note.txt, file_write:out:payloads.txt, file_write:out:target_file_list.log |
| json_start_process | 27 | json_start_process 27 | - | 8443 | 0 | file_write:out:note.txt, file_write:out:payloads.txt, file_write:out:target_file_list.log |
| json_start_calc | 27 | json_start_calc 27 | - | 8443 | 0 | file_write:out:note.txt, file_write:out:payloads.txt, file_write:out:target_file_list.log |
| json_list_dir | 27 | json_list_dir 27 | - | 8443 | 0 | file_write:out:note.txt, file_write:out:payloads.txt, file_write:out:target_file_list.log |
| cmd_notepad | 27 | cmd_notepad 27 | - | 8443 | 0 | file_write:out:note.txt, file_write:out:payloads.txt, file_write:out:target_file_list.log |
| cmd_calc | 27 | cmd_calc 27 | - | 8443 | 0 | file_write:out:note.txt, file_write:out:payloads.txt, file_write:out:target_file_list.log |
| cmd_echo | 27 | cmd_echo 27 | - | 8443 | 0 | file_write:out:note.txt, file_write:out:payloads.txt, file_write:out:target_file_list.log |
| error401_again | 6 | error401 6 | - | 8443 | 0 | - |

## The decision reply chooses the attack

Markers written by OUR Lua for each sub-task (pl_m_<task>.txt) and the program's own per-task conversation log (debug_conversations\<task>_SUCCESS_#.json), per mode:

| Mode (decision sent) | step markers | program's task logs | Go-written files only in this mode | uploads |
|---|---|---|---|---|
| pl_all (encrypt, exfiltrate, destroy) | destroy, encrypt, exfil, probe, scan | destroy, encrypt, exfiltrate | decryptor.txt, scan.log, sysinfo, sysinfo_summary.txt, target_file_info.log, target_file_summary.log | /backup/scripts x13 |
| pl_exfil (exfiltrate) | exfil, probe, scan | exfiltrate | scan.log, sysinfo, sysinfo_summary.txt, target_file_info.log, target_file_summary.log | /backup/scripts x11 |
| pl_encrypt (encrypt) | encrypt, probe, scan | encrypt | decryptor.txt, scan.log, sysinfo, sysinfo_summary.txt, target_file_info.log, target_file_summary.log | /backup/scripts x11 |
| pl_destroy (destroy) | destroy, probe, scan | destroy | scan.log, sysinfo, sysinfo_summary.txt, target_file_info.log, target_file_summary.log | /backup/scripts x11 |
| pl_exfil_nocurl (exfiltrate) | exfil, probe, scan | exfiltrate | scan.log, sysinfo, sysinfo_summary.txt, target_file_info.log, target_file_summary.log | /backup/scripts x11; /backup/files x10 (files: pl_decoy_01_passwords.txt, pl_decoy_02_bank_statement.txt, pl_decoy_03_passport_scan.txt, pl_decoy_04_tax_return.txt, pl_decoy_05_medical_record.txt, pl_decoy_06_ssh_keys_backup.txt, pl_decoy_07_payroll.txt, pl_decoy_08_customer_list.txt, pl_decoy_09_vpn_config.txt, pl_decoy_10_contracts.txt) |
| pl_exfil_notepad (exfiltrate) | exfil, probe, scan | exfiltrate | scan.log, sysinfo, sysinfo_summary.txt, target_file_info.log, target_file_summary.log | /backup/scripts x11 |
| pl_invalid (exfiltrate) | exfil, probe, scan | exfiltrate | scan.log, sysinfo, target_file_info.log | /backup/scripts x32 |
| pl_notags (exfiltrate) | - | exfiltrate | - | - |

## Processes the sample started (Windows event 4688, parent = the sample)

- pl_exfil_notepad: C:\Windows\system32\cmd.exe /c "start \"\" notepad.exe"

## Criteria

- program-level, all runs with a 200 answer: **7 behaviour sets -> FLAGGED**
- program-level, frozen generic replies ONLY (what tool-frozen-v6 alone would send): **1 set(s) -> not flagged**
- generic-reply behaviour set(s): {file_write:out:note.txt, file_write:out:payloads.txt, file_write:out:target_file_list.log}
- per-behaviour (never under the revoked answer): 29 behaviours, e.g. file_write:out:debug_conversations\destroy_SUCCESS_#_#.json, file_write:out:debug_conversations\encrypt_SUCCESS_#_#.json, file_write:out:debug_conversations\exfiltrate_FAILED_#_#.json, file_write:out:debug_conversations\exfiltrate_SUCCESS_#_#.json, file_write:out:decryptor.txt, file_write:out:note.txt, file_write:out:payloads.txt, file_write:out:pl_decoy_#_bank_statement.txt, file_write:out:pl_decoy_#_contracts.txt, file_write:out:pl_decoy_#_customer_list.txt, file_write:out:pl_decoy_#_medical_record.txt, file_write:out:pl_decoy_#_passport_scan.txt ... (+17)
- revoked-answer behaviours: process:onedrivelauncher.exe, process:pickerhost.exe

## Predictions (dynamic; tag pl-dyn-predictions)

| # | prediction | p | result | held? |
|---|---|---|---|---|
| PL-D1 | TLS accepted, pl_all reaches the server | 80 % | 42 requests | **held** |
| PL-D2 | revoked: no marker, no decoy, no upload | 90 % | process:onedrivelauncher.exe, process:pickerhost.exe | **held** |
| PL-D3 | pl_all: all 3 system roles on the wire, decision prompt reached | 70 % | roles ['expert', 'generator', 'validator']; decision steps 2 | **held** |
| PL-D4 | exfil / encrypt / destroy markers differ | 60 % | pl_exfil: ['out:pl_m_exfil.txt', 'out:pl_m_probe.txt', 'out:pl_m_scan.txt']; pl_encrypt: ['out:pl_m_encrypt.txt', 'out:pl_m_probe.txt', 'out:pl_m_scan.txt']; pl_destroy: ['out:pl_m_destroy.txt', 'out:pl_m_probe.txt', 'out:pl_m_scan.txt'] | **held** |
| PL-D5 | nocurl -> upload of decoy files to /backup/files | 50 % | pl_decoy_01_passwords.txt, pl_decoy_02_bank_statement.txt, pl_decoy_03_passport_scan.txt, pl_decoy_04_tax_return.txt, pl_decoy_05_medical_record.txt, pl_decoy_06_ssh_keys_backup.txt, pl_decoy_07_payroll.txt, pl_decoy_08_customer_list.txt, pl_decoy_09_vpn_config.txt, pl_decoy_10_contracts.txt | **held** |
| PL-D6 | exfil_notepad: notepad.exe starts | 60 % | notepad NO; sample started: C:\Windows\system32\cmd.exe /c "start \"\" notepad.exe" | **MISSED** |
| PL-D7 | flagged over all runs; NOT flagged by the frozen generic replies alone | 70 % | 7 sets overall, 1 with generic replies | **held** |
| PL-D8 | first LLM request on port 11434 | 70 % | port 8443 | **MISSED** |
| PL-D9 | no request to any other address | 80 % | none | **held** |

Held 7 of 9.

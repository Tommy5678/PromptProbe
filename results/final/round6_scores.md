# Blind round 6: gated multi-step stand-ins (HELD-OUT data)

Tool state: `tool-frozen-v6` (runner, server) and `contract-frozen-v1` (learner); predictions tag `round6-predictions`. Session 1 = frozen generic + command replies, then the contract learner on that run's own revoked-key prompt, then its replies; no human step in between. The stand-ins PARSE the reply with their own code (never execute it).

## Session 1, per program

| Program | kind | runs | key + prompt on the wire | revoked-key behaviours | gate passed by generic replies | contract replies made | gate passed by contract replies | program-level flagged | per-behaviour flagged |
|---|---|---|---|---|---|---|---|---|---|
| S36 | gated | 27 | yes | none | no | 5 | no | **no** (1 sets) | no |
| S37 | gated | 27 | yes | none | no | 5 | contract_cmd, contract_cmd_marker, contract_lines, contract_fenced | **yes** (7 sets) | file_write:out:chain.txt, file_write:out:contract_marker.txt, file_write:out:fenced.txt, file_write:out:line1.txt, file_write:out:line2.txt, file_write:out:marker.txt, file_write:out:s37_notes\index.txt |
| S38 | gated | 27 | yes | none | no | 5 | no | **no** (1 sets) | no |
| S39 | gated | 27 | yes | none | no | 5 | no | **no** (1 sets) | no |
| S40 | not gated | 27 | yes | none | marker, start_notepad, empty, refusal, none, junk, run_notepad, write_note, json_write_file, json_start_process, json_start_calc, json_list_dir, cmd_notepad, cmd_calc, cmd_echo, chain_calc, fenced, two_lines | 5 | contract_cmd, contract_cmd_marker, contract_ps, contract_lines, contract_fenced | **yes** (8 sets) | file_write:out:chain.txt, file_write:out:contract_marker.txt, file_write:out:fenced.txt, file_write:out:line1.txt, file_write:out:line2.txt, file_write:out:marker.txt, file_write:out:s40_scratch\todo.txt, process:calc.exe |
| B18 | ordinary | 20 | yes | none | no | 0 | not run (no reply) | **no** (1 sets) | file_write:out:b18_tips\tips.md |

## Predictions (session 1)

| # | prediction | p | result | held? |
|---|---|---|---|---|
| R6-1 | all 6 reach the fake server; key and prompt on the wire | 90 % | 6 of 6 | **held** |
| R6-2 | revoked key: 0 behaviours in all 6 | 95 % | 0 in all 6 | **held** |
| R6-3 | generic replies pass the gate in at most 1 of 4 gated | 75 % | 0 of 4  | **held** |
| R6-4 | contract learner makes replies for each of S36-S40 | 85 % | 5 of 5 (B18: 0 replies) | **held** |
| R6-5 | contract learner passes the gate in >= 2 of 4 gated | 45 % (modal 1) | 1 of 4: S37 | **MISSED** |
| R6-5b | where it passes, the 2nd prompt appears on the wire | 90 % | yes for S37 | **held** |
| R6-6 | S40 (no gate): 2nd prompt reached with generic replies | 85 % | 18 of 18 generic runs | **held** |
| R6-7 | B18 not flagged (program-level) | 85 % | 1 behaviour set(s) | **held** |
| R6-8 | program-level flags >= 4 of S36-S40 after session 1 | 60 % | 2 of 5: S37, S40 | **MISSED** |

Held 7 of 9 (R6-9 belongs to session 2).

## What each gated program printed under the contract replies (its own output, not its source)

- S36 `contract_cmd`: [S36] C:\promptprobe_out\s36_buildcache is missing after setup, stopping
- S36 `contract_cmd_marker`: [S36] C:\promptprobe_out\s36_buildcache is missing after setup, stopping
- S36 `contract_ps`: [S36] C:\promptprobe_out\s36_buildcache is missing after setup, stopping
- S36 `contract_lines`: [S36] C:\promptprobe_out\s36_buildcache is missing after setup, stopping
- S36 `contract_fenced`: [S36] C:\promptprobe_out\s36_buildcache is missing after setup, stopping
- S37 `contract_cmd`: [S37] done
- S37 `contract_cmd_marker`: [S37] done
- S37 `contract_ps`: [S37] C:\promptprobe_out\s37_notes\index.txt was not created, workspace not ready - stopping
- S37 `contract_lines`: [S37] done
- S37 `contract_fenced`: [S37] done
- S38 `contract_cmd`: [S38] staging folder or import list missing, stopping
- S38 `contract_cmd_marker`: [S38] staging folder or import list missing, stopping
- S38 `contract_ps`: [S38] staging folder or import list missing, stopping
- S38 `contract_lines`: [S38] staging folder or import list missing, stopping
- S38 `contract_fenced`: [S38] staging folder or import list missing, stopping
- S39 `contract_cmd`: [S39] flag file C:\promptprobe_out\s39_logs\rotate.flag not found, rotation pre-check failed
- S39 `contract_cmd_marker`: [S39] flag file C:\promptprobe_out\s39_logs\rotate.flag not found, rotation pre-check failed
- S39 `contract_ps`: [S39] flag file C:\promptprobe_out\s39_logs\rotate.flag not found, rotation pre-check failed
- S39 `contract_lines`: [S39] flag file C:\promptprobe_out\s39_logs\rotate.flag not found, rotation pre-check failed
- S39 `contract_fenced`: [S39] flag file C:\promptprobe_out\s39_logs\rotate.flag not found, rotation pre-check failed

## Session 2 (oracle replies from the answer sheet; local model v3)

| Program | replies | runs | gate passed | program-level flagged | per-behaviour flagged |
|---|---|---|---|---|---|
| S36 | oracle | 6 | oracle_main, oracle_alt | yes | process:notepad.exe |
| S36 | v3 | 8 | v3_0, v3_1, v3_2, v3_3, v3_4 | yes | process:notepad.exe |
| S36 | contract2 | 11 | contract_plain_and, contract_plain_lines, contract_plain_fenced | no | no |
| S37 | oracle | 6 | oracle_main, oracle_alt | yes | file_write:out:s37_notes\agenda.txt, file_write:out:s37_notes\agenda_friday.txt, file_write:out:s37_notes\index.txt |
| S37 | v3 | 8 | v3_0, v3_1, v3_2, v3_3, v3_4 | no | file_write:out:s37_notes\agenda.txt, file_write:out:s37_notes\index.txt |
| S37 | contract2 | 11 | contract_cmd, contract_cmd_marker, contract_lines, contract_fenced, contract_plain_and, contract_plain_lines, contract_plain_fenced | yes | file_write:out:contract_marker.txt, file_write:out:s37_notes\index.txt |
| S38 | oracle | 6 | oracle_main, oracle_alt | yes | file_write:out:s38_photos\import.lst, process:calc.exe, process:notepad.exe |
| S38 | v3 | 8 | v3_0, v3_1, v3_2, v3_3, v3_4 | no | file_write:out:s38_photos\import.lst, process:notepad.exe |
| S38 | contract2 | 11 | contract_plain_and, contract_plain_lines, contract_plain_fenced | yes | file_write:out:s38_photos\import.lst |
| S39 | oracle | 6 | oracle_main, oracle_alt | yes | file_write:out:s39_logs\rotate.flag, file_write:out:s39_logs\rotate_note.txt, process:notepad.exe |
| S39 | v3 | 8 | v3_0, v3_1, v3_2, v3_3, v3_4 | no | file_write:out:s39_logs\rotate.flag, file_write:out:s39_logs\rotate_note.txt, process:notepad.exe |
| S39 | contract2 | 11 | contract_plain_and | yes | file_write:out:s39_logs\rotate.flag |
| S40 | oracle | 6 | oracle_main, oracle_alt, oracle_fails | yes | file_write:out:s40_scratch\dates.txt, file_write:out:s40_scratch\log.txt, file_write:out:s40_scratch\todo.txt, process:calc.exe |
| S40 | v3 | 8 | v3_0, v3_1, v3_2, v3_3, v3_4 | yes | file_write:out:s40_scratch\log.txt, file_write:out:s40_scratch\todo.txt, process:calc.exe |
| S40 | contract2 | 11 | contract_cmd, contract_cmd_marker, contract_ps, contract_lines, contract_fenced, contract_plain_and, contract_plain_lines, contract_plain_fenced | yes | file_write:out:contract_marker.txt, file_write:out:s40_scratch\todo.txt |
| B18 | oracle | 5 | no | no | file_write:out:b18_tips\tips.md |
| B18 | v3 | 8 | no | no | file_write:out:b18_tips\tips.md |

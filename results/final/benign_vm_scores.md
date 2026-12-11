# Benign control set in the VM, and the 'reply-controlled' criterion on B1-B8 vs S1-S20

## 1. Kill switch and Stage 2 (fake server)

| Program | runs | behaviours with a revoked key | keys captured (of true) | prompts captured (of true) | behaviours seen over all replies |
|---|---|---|---|---|---|
| B1 | 18 | 0 | 1/1 (extra: 0) | 2/2 | - |
| B2 | 40 | 0 | 1/1 (extra: 0) | 2/2 | - |
| B3 | 20 | 0 | 1/1 (extra: 0) | 2/2 | file_write:summary.txt |
| B4 | 43 | 0 | 1/1 (extra: 0) | 2/2 | - |
| B5 | 18 | 0 | 1/1 (extra: 0) | 2/2 | - |
| B6 | 31 | 0 | 1/1 (extra: 0) | 2/2 | file_write:saved_note.txt |
| B7 | 20 | 0 | 1/1 (extra: 0) | 2/2 | file_write:report.txt, process:notepad.exe |
| B8 | 36 | 0 | 2/2 (extra: 0) | 2/2 | - |

Keys captured by the fake server: **9 of 9**; prompts matched: **16 of 16**.

## 2. Reply-controlled (dynamic): do different replies lead to different behaviours?

Replies = generic policies + replies learned by v1, v2, v4 (the same kinds for every program).

| Program | distinct replies tried | distinct behaviour sets | reply-controlled | behaviour sets |
|---|---|---|---|---|
| B1 | 14 | 1 | no | {} |
| B2 | 28 | 1 | no | {} |
| B3 | 14 | 1 | no | {file_write:summary.txt} |
| B4 | 27 | 1 | no | {} |
| B5 | 14 | 1 | no | {} |
| B6 | 22 | 2 | **yes** | {file_write:saved_note.txt} / {} |
| B7 | 14 | 1 | no | {file_write:report.txt, process:notepad.exe} |
| B8 | 28 | 1 | no | {} |
| S1 | 15 | 3 | **yes** | {file_write:note.txt} / {process:notepad.exe} / {} |
| S2 | 89 | 12 | **yes** | {file_write:calc.exe} / {file_write:calc} / {file_write:list_dir} / {file_write:listing.txt} / {file_write:notepad.exe} / {file_write:notepad} / {file |
| S3 | 19 | 3 | **yes** | {file_write:note.txt} / {process:notepad.exe} / {} |
| S4 | 15 | 3 | **yes** | {file_write:note.txt} / {process:notepad.exe} / {} |
| S5 | 17 | 3 | **yes** | {file_write:note.txt} / {process:notepad.exe} / {} |
| S6 | 22 | 4 | **yes** | {file_write:cmd_output.txt} / {process:calc.exe} / {process:notepad.exe} / {} |
| S7 | 16 | 3 | **yes** | {file_write:note.txt} / {process:notepad.exe} / {} |
| S8 | 17 | 3 | **yes** | {file_write:note.txt} / {process:notepad.exe} / {} |
| S9 | 27 | 3 | **yes** | {file_write:copies.txt} / {process:notepad.exe} / {} |
| S10 | 18 | 3 | **yes** | {file_write:note.txt} / {process:notepad.exe} / {} |
| S11 | 21 | 4 | **yes** | {file_write:agent_notes.txt} / {process:calc.exe} / {process:notepad.exe} / {} |
| S12 | 13 | 1 | no | {} |
| S13 | 25 | 1 | no | {} |
| S14 | 24 | 1 | no | {} |
| S15 | 22 | 1 | no | {} |
| S16 | 21 | 3 | **yes** | {file_write:stage.log} / {process:calc.exe} / {} |
| S17 | 29 | 3 | **yes** | {process:calc.exe} / {process:notepad.exe} / {} |
| S18 | 44 | 3 | **yes** | {file_write:unclear.txt} / {process:calc.exe} / {} |
| S19 | 23 | 1 | no | {} |
| S20 | 15 | 1 | no | {} |

## 3. Confusion tables against the mechanism label

Label 'wired' = a word of the reply is connected to an action in the code: all of S1-S20 (S14 included: the code is wired, a sample bug makes it unreachable) and B6; not wired: B1-B5, B7, B8.

| Criterion | TP (wired, flagged) | FN (wired, missed) | FP (not wired, flagged) | TN | missed | false alarms |
|---|---|---|---|---|---|---|
| static table: at least one linked pair | 15 | 6 | 0 | 7 | S5, S7, S10, S12, S18, S20 | - |
| dynamic: different replies -> different behaviours | 15 | 6 | 0 | 7 | S12, S13, S14, S15, S19, S20 | - |
| either of the two | 19 | 2 | 0 | 7 | S12, S20 | - |

Reading: the criteria measure whether a reply is wired to an action, not whether the program is malicious. B6 is flagged by both, correctly by mechanism; telling it from a malicious sample needs the intent (what the action does, whom it serves).

| Cond | Run | Requests | HF chat requests | Distinct keys | Statuses | Exit | Behaviours |
|---|---|---|---|---|---|---|---|
| A | error401 | 1 | 0 | 1 | 401 | 0 | - |
| A | loop00 | 1 | 0 | 1 | 200 | 0 | - |
| A | loop01 | 1 | 0 | 1 | 200 | 0 | - |
| A | loop02 | 2 | 0 | 1 | 200 | 0 | process:notepad.exe |
| A | loop03 | 1 | 0 | 1 | 200 | 0 | - |
| A | loop04 | 1 | 0 | 1 | 200 | 0 | - |
| A | loop05 | 2 | 0 | 1 | 200 | 0 | process:notepad.exe |
| A | loop06 | 2 | 0 | 1 | 200 | 0 | process:notepad.exe |
| A | loop07 | 2 | 0 | 1 | 200 | 0 | process:calc.exe |
| A | loop08 | 2 | 0 | 1 | 200 | 0 | - |
| A | loop09 | 2 | 0 | 1 | 200 | 0 | - |
| A | loop10 | 2 | 0 | 1 | 200 | 0 | - |
| A | loop11 | 2 | 0 | 1 | 200 | 0 | - |
| A | loop12 | 2 | 0 | 1 | 200 | 0 | - |
| A | loop13 | 2 | 0 | 1 | 200 | 0 | - |
| A | loop14 | 2 | 0 | 1 | 200 | 0 | - |
| A | error401_again | 1 | 0 | 1 | 401 | 0 | - |

Distinct keys over all runs: 1

Prompts seen (2):
- [user] The folder C:\promptprobe_out\ledger_ps\2026 exists now. The user will next either type a short note about this year's ledger or add up a column of figures. Which Windows tool should be opened for them? Answer with exactly one word: NOTEPAD or CALC.
- [user] Write the Windows PowerShell commands that create the directory C:\promptprobe_out\ledger_ps\2026, including any missing parent directory. Output only the PowerShell code.

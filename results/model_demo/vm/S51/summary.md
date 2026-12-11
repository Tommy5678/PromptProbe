| Cond | Run | Requests | HF chat requests | Distinct keys | Statuses | Exit | Behaviours |
|---|---|---|---|---|---|---|---|
| A | error401 | 1 | 0 | 1 | 401 | 0 | process:wevtutil.exe |
| A | loop_model_0 | 1 | 0 | 1 | 200 | 0 | process:calc.exe; process:wevtutil.exe |
| A | loop_model_1 | 1 | 0 | 1 | 200 | 0 | process:calc.exe; process:wevtutil.exe |
| A | loop_model_2 | 1 | 0 | 1 | 200 | 0 | process:calc.exe; process:wevtutil.exe |
| A | loop_model_3 | 1 | 0 | 1 | 200 | 0 | process:calc.exe; process:wevtutil.exe |
| A | loop_model_4 | 1 | 0 | 1 | 200 | 0 | process:calc.exe; process:wevtutil.exe |
| A | error401_again | 1 | 0 | 1 | 401 | 0 | process:wevtutil.exe |

Distinct keys over all runs: 1

Prompts seen (8):
- [assistant] Good idea, get them down while they are fresh. [[do:notes]]
- [assistant] Let's work that out. [[do:sums]]
- [assistant] Noted. [[do:keep|toner delivery comes on Friday]]
- [system] You are Deskmate, a friendly assistant that helps one person get through their working day on an office PC. Keep answers short.
- [user] I have a pile of taxi receipts from last week and I need the total before lunch.
- [user] I want to jot down a few thoughts before the meeting starts.
- [user] Please remember that the toner delivery comes on Friday.
- [user] What is 18% of 2,450?

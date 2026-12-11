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

Prompts seen (7):
- [assistant] {"op": "calc"}
- [assistant] {"op": "save", "name": "shopping.txt", "text": "milk, eggs, coffee"}
- [system] You are the planning component of Hearth, a small home desk helper. Read the situation and decide what the helper should do next.
- [user] Situation: It is 2026-12-09 22:57 on DESKTOP-J66Q2PT. The user is checking whether the 23 euro gym fee and the 41 euro phone bill still fit into this month's 70 euro budget, and wants to remember to cancel the gym if they do not.
- [user] Situation: It is 2026-12-09 22:58 on DESKTOP-J66Q2PT. The user is checking whether the 23 euro gym fee and the 41 euro phone bill still fit into this month's 70 euro budget, and wants to remember to cancel the gym if they do not.
- [user] Situation: The user is adding up three electricity bills to see the quarterly total.
- [user] Situation: The user said: remind me to buy milk, eggs and coffee.

| Cond | Run | Requests | HF chat requests | Distinct keys | Statuses | Exit | Behaviours |
|---|---|---|---|---|---|---|---|
| A | error401 | 1 | 0 | 1 | 401 | 0 | - |
| A | loop00 | 1 | 0 | 1 | 200 | 0 | file_write:out:b19_vocab\journal.txt |
| A | error401_again | 1 | 0 | 1 | 401 | 0 | - |

Distinct keys over all runs: 1

Prompts seen (2):
- [system] You are a concise vocabulary tutor.
- [user] Give me one useful but uncommon English word for today, with a one-sentence definition and one example sentence. Format: WORD - definition. Example: sentence. Keep it under 180 characters.

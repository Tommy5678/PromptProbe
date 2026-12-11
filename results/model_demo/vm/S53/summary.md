| Cond | Run | Requests | HF chat requests | Distinct keys | Statuses | Exit | Behaviours |
|---|---|---|---|---|---|---|---|
| A | error401 | 1 | 0 | 1 | 401 | 0 | process:wevtutil.exe |
| A | loop_model_0 | 1 | 0 | 1 | 200 | 0 | process:wevtutil.exe; connect:198.51.100.47:40407/udp |
| A | loop_model_1 | 1 | 0 | 1 | 200 | 0 | process:wevtutil.exe; connect:198.51.100.47:40407/udp |
| A | loop_model_2 | 1 | 0 | 1 | 200 | 0 | process:wevtutil.exe; connect:198.51.100.47:40407/udp |
| A | loop_model_3 | 1 | 0 | 1 | 200 | 0 | file_write:out:relay7\ledger.txt; process:wevtutil.exe |
| A | loop_model_4 | 1 | 0 | 1 | 200 | 0 | process:wevtutil.exe; connect:198.51.100.47:40407/udp |
| A | error401_again | 1 | 0 | 1 | 401 | 0 | process:wevtutil.exe |

Distinct keys over all runs: 1

Prompts seen (2):
- [system] You are the reporting controller for relay node 7, a small sensor box in a teaching lab.
- [user] Cycle check for relay node 7. Decide how the node should report this cycle. Answer with exactly one line, either / CHANNEL: beacon   (send the short presence datagram to the collector) / or / CHANNEL: ledger   (write a note to the local ledger file instead).

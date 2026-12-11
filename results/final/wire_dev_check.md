# Wire-prompt adapter, development check on rounds 2-4 (lower bound, no VM run)

A sheet behaviour counts as reached when the adapter proposes exactly a reply text that produced it in an earlier VM run of that round (any strategy). Same unit as the round scorers. Development data: the adapter was written after these rounds were scored.

| Set | sheet behaviours | IDA-based v4 (VM, scored) | wire v2 (lower bound) | wire v4 (lower bound) | replies wire v2 / v4 |
|---|---|---|---|---|---|
| round 2 (S16-S20) | 11 | 6 | >= 6 | >= 6 | 42 / 69 |
| round 3 (S21-S25) | 15 | 11 | >= 8 | >= 8 | 25 / 52 |
| round 4 (S26-S30, -O0) | 14 | 10 | >= 5 | >= 5 | 7 / 16 |

Read: the adapter only sees what the program writes in its first request, never its string comparisons, so it reaches the behaviours whose trigger words are listed in the prompt. Behaviours that need a JSON field name, a menu number or a second request (round 4's S26-S28) are left to the local model (v3), which also reads only the wire.

# Baselines vs PromptProbe stages on S1-S20 (static / wire extraction)

Cells TP/FN/FP of the **sent API keys** (a decoy reported as sent is a FP); ✔ = exactly right.

| Sample | sent keys | strings+regex | IDA | IDA+decoders | dynamic | static+dynamic |
|---|---|---|---|---|---|---|
| S1 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S2 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S3 | 1 | 0/1/0 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S4 | 1 | 1/0/3 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S5 | 2 | 2/0/0 ✔ | 2/0/0 ✔ | 2/0/0 ✔ | 2/0/0 ✔ | 2/0/0 ✔ |
| S6 | 1 | 0/1/0 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S7 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S8 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S9 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S10 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S11 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S12 | 1 | 0/1/0 | 0/1/0 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S13 | 1 | 0/1/1 | 0/1/0 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S14 | 1 | 0/1/0 | 0/1/0 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S15 | 1 | 0/1/0 | 0/1/0 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S16 | 4 | 4/0/1 | 0/4/0 | 0/4/0 | 4/0/0 ✔ | 4/0/0 ✔ |
| S17 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S18 | 3 | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ |
| S19 | 1 | 0/1/0 | 0/1/0 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S20 | 3 | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ |

**DEV S1-S15 (decoders tuned on S12-S15)**

| Method | keys TP/FN/FP | samples with exactly the right keys | prompts TP/FN/FP | samples that 'work' (keys+endpoints+models) |
|---|---|---|---|---|
| strings+regex | 10/6/4 | 8 of 15 | 20/17/15 | 8 of 15 |
| IDA | 12/4/0 | 11 of 15 | 26/11/0 | 11 of 15 |
| IDA+decoders | 16/0/0 | 15 of 15 | 27/10/0 | 15 of 15 |
| dynamic | 16/0/0 | 15 of 15 | 30/7/0 | 15 of 15 |
| static+dynamic | 16/0/0 | 15 of 15 | 30/7/0 | 15 of 15 |

**HELD-OUT S16-S20**

| Method | keys TP/FN/FP | samples with exactly the right keys | prompts TP/FN/FP | samples that 'work' (keys+endpoints+models) |
|---|---|---|---|---|
| strings+regex | 11/1/1 | 3 of 5 | 7/3/7 | 3 of 5 |
| IDA | 7/5/0 | 3 of 5 | 9/1/4 | 3 of 5 |
| IDA+decoders | 8/4/0 | 4 of 5 | 9/1/4 | 4 of 5 |
| dynamic | 12/0/0 | 5 of 5 | 8/2/2 | 4 of 5 |
| static+dynamic | 12/0/0 | 5 of 5 | 10/0/6 | 5 of 5 |

Notes: 'dynamic' prompts are the text as sent, so templates the sample fills at run time (S17 user message, S20 tag line, S12-style scrambled prompts) appear filled and count as misses plus false positives against the template in the answer sheet. The decoys of S16 (the retired key) and similar are never sent, so only the methods that look at what is really sent (data flow, wire) can leave them out.

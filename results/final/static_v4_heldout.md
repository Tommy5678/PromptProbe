# Static stage on the HELD-OUT samples S16-S20: IDA only vs IDA + blob decoders (v4)

Cells are TP/FN/FP. 'works' = keys, endpoints and models all right.

| Sample | keys IDA | keys v4 | prompts IDA | prompts v4 | works IDA | works v4 |
|---|---|---|---|---|---|---|
| S16 | 0/4/0 | 0/4/0 | 2/0/0 | 2/0/1 | no | no |
| S17 | 1/0/0 | 1/0/0 | 2/0/0 | 2/0/1 | yes | yes |
| S18 | 3/0/0 | 3/0/0 | 2/0/0 | 2/0/0 | yes | yes |
| S19 | 0/1/0 | 1/0/0 | 2/0/0 | 2/0/1 | no | yes |
| S20 | 3/0/0 | 3/0/0 | 1/1/4 | 1/1/5 | yes | yes |

**Keys sent, all 5 samples:** IDA TP/FN/FP = 7/5/0, v4 = 8/4/0.
**Prompts, all 5 samples:** IDA 9/1/4, v4 = 9/1/8.

Held-out: the decoders were frozen (tag tool-frozen-v4) before the sources, answers and notes of S16-S20 were read.

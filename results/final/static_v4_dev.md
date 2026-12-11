# Static stage on the development samples S1-S15: IDA only vs IDA + blob decoders (v4)

Cells are TP/FN/FP. 'works' = keys, endpoints and models all right.

| Sample | keys IDA | keys v4 | prompts IDA | prompts v4 | works IDA | works v4 |
|---|---|---|---|---|---|---|
| S1 | 1/0/0 | 1/0/0 | 2/0/0 | 2/0/0 | yes | yes |
| S2 | 1/0/0 | 1/0/0 | 2/0/0 | 2/0/0 | yes | yes |
| S3 | 1/0/0 | 1/0/0 | 2/0/0 | 2/0/0 | yes | yes |
| S4 | 1/0/0 | 1/0/0 | 2/0/0 | 2/0/0 | yes | yes |
| S5 | 2/0/0 | 2/0/0 | 2/0/0 | 2/0/0 | yes | yes |
| S6 | 1/0/0 | 1/0/0 | 2/0/0 | 2/0/0 | yes | yes |
| S7 | 1/0/0 | 1/0/0 | 2/0/0 | 2/0/0 | yes | yes |
| S8 | 1/0/0 | 1/0/0 | 2/0/0 | 2/0/0 | yes | yes |
| S9 | 1/0/0 | 1/0/0 | 2/0/0 | 2/0/0 | yes | yes |
| S10 | 1/0/0 | 1/0/0 | 2/0/0 | 2/0/0 | yes | yes |
| S11 | 1/0/0 | 1/0/0 | 0/7/0 | 1/6/0 | yes | yes |
| S12 | 0/1/0 | 1/0/0 | 1/1/0 | 1/1/2 | no | yes |
| S13 | 0/1/0 | 1/0/0 | 2/0/0 | 2/0/0 | no | yes |
| S14 | 0/1/0 | 1/0/0 | 1/1/0 | 2/0/0 | no | yes |
| S15 | 0/1/0 | 1/0/0 | 2/2/0 | 2/2/0 | no | yes |

**Keys sent, all 15 samples:** IDA TP/FN/FP = 12/4/0, v4 = 16/0/0.
**Prompts, all 15 samples:** IDA 26/11/0, v4 = 28/9/2.

Development set: the decoders were written and tuned while looking at S12-S15. This is NOT a held-out result.

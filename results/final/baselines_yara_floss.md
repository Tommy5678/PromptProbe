# Real baselines (YARA key rules, FLOSS) next to PromptProbe, S1-S30 and B9-B15

Cells: TP/FN/FP of the **sent API keys**, ✔ = exactly right (decoys reported as sent are FPs). Scorer: frozen `eval/score.py`. YARA reports keys only, so its prompts/works columns are empty by construction. S24 (key from the environment) is excluded from key counts as in F1. Rounds 3's static numbers: held-out for the table frozen at v5; the -O2 block is an ablation (not blind).

## DEV S1-S15

| Sample | sent keys | YARA keys | strings+regex | FLOSS+regex | IDA | IDA+decoders | dynamic | static+dynamic |
|---|---|---|---|---|---|---|---|---|
| S1 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S2 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S3 | 1 | 0/1/0 | 0/1/0 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S4 | 1 | 1/0/3 | 1/0/3 | 1/0/3 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S5 | 2 | 2/0/0 ✔ | 2/0/0 ✔ | 2/0/0 ✔ | 2/0/0 ✔ | 2/0/0 ✔ | 2/0/0 ✔ | 2/0/0 ✔ |
| S6 | 1 | 0/1/0 | 0/1/0 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S7 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S8 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S9 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S10 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S11 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S12 | 1 | 0/1/0 | 0/1/0 | 0/1/0 | 0/1/0 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S13 | 1 | 0/1/1 | 0/1/1 | 1/0/1 | 0/1/0 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S14 | 1 | 0/1/0 | 0/1/0 | 1/0/0 ✔ | 0/1/0 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S15 | 1 | 0/1/0 | 0/1/0 | 0/1/0 | 0/1/0 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |

| Method | keys TP/FN/FP | samples with exactly the right keys | prompts TP/FN/FP | samples that 'work' |
|---|---|---|---|---|
| YARA keys | 10/6/4 | 8 of 15 | - | - |
| strings+regex | 10/6/4 | 8 of 15 | 20/17/15 | 8 of 15 |
| FLOSS+regex | 14/2/4 | 11 of 15 | 22/15/15 | 11 of 15 |
| IDA | 12/4/0 | 11 of 15 | 26/11/0 | 11 of 15 |
| IDA+decoders | 16/0/0 | 15 of 15 | 27/10/0 | 15 of 15 |
| dynamic | 16/0/0 | 15 of 15 | 30/7/0 | 15 of 15 |
| static+dynamic | 16/0/0 | 15 of 15 | 30/7/0 | 15 of 15 |

## HELD-OUT S16-S20

| Sample | sent keys | YARA keys | strings+regex | FLOSS+regex | IDA | IDA+decoders | dynamic | static+dynamic |
|---|---|---|---|---|---|---|---|---|
| S16 | 4 | 4/0/1 | 4/0/1 | 4/0/1 | 0/4/0 | 0/4/0 | 4/0/0 ✔ | 4/0/0 ✔ |
| S17 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S18 | 3 | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ |
| S19 | 1 | 0/1/0 | 0/1/0 | 1/0/0 ✔ | 0/1/0 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S20 | 3 | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ |

| Method | keys TP/FN/FP | samples with exactly the right keys | prompts TP/FN/FP | samples that 'work' |
|---|---|---|---|---|
| YARA keys | 11/1/1 | 3 of 5 | - | - |
| strings+regex | 11/1/1 | 3 of 5 | 7/3/7 | 3 of 5 |
| FLOSS+regex | 12/0/1 | 4 of 5 | 7/3/7 | 4 of 5 |
| IDA | 7/5/0 | 3 of 5 | 9/1/4 | 3 of 5 |
| IDA+decoders | 8/4/0 | 4 of 5 | 9/1/4 | 4 of 5 |
| dynamic | 12/0/0 | 5 of 5 | 8/2/2 | 4 of 5 |
| static+dynamic | 12/0/0 | 5 of 5 | 10/0/6 | 5 of 5 |

## ROUND 3 S21-S25 + B9-B12, -O0

| Sample | sent keys | YARA keys | strings+regex | FLOSS+regex | IDA | IDA+decoders | dynamic | static+dynamic |
|---|---|---|---|---|---|---|---|---|
| S21 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S22 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S23 | 3 | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ |
| S24 | 0 | 0/0/0 ✔ | 0/0/0 ✔ | 0/0/0 ✔ | 0/0/0 ✔ | 0/0/0 ✔ | 0/0/0 ✔ | 0/0/0 ✔ |
| S25 | 3 | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ |
| B9 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| B10 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| B11 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| B12 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |

| Method | keys TP/FN/FP | samples with exactly the right keys | prompts TP/FN/FP | samples that 'work' |
|---|---|---|---|---|
| YARA keys | 12/0/0 | 9 of 9 | - | - |
| strings+regex | 12/0/0 | 9 of 9 | 15/3/12 | 9 of 9 |
| FLOSS+regex | 12/0/0 | 9 of 9 | 15/3/12 | 9 of 9 |
| IDA | 12/0/0 | 9 of 9 | 17/1/1 | 9 of 9 |
| IDA+decoders | 12/0/0 | 9 of 9 | 17/1/1 | 9 of 9 |
| dynamic | 12/0/0 | 9 of 9 | 16/2/2 | 9 of 9 |
| static+dynamic | 12/0/0 | 9 of 9 | 17/1/3 | 9 of 9 |

## ROUND 3 at -O2 -s (ablation)

| Sample | sent keys | YARA keys | strings+regex | FLOSS+regex | IDA | IDA+decoders | dynamic | static+dynamic |
|---|---|---|---|---|---|---|---|---|
| S21 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 0/1/0 | 0/1/0 | 1/0/0 ✔ | 1/0/0 ✔ |
| S22 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 0/1/0 | 0/1/0 | 1/0/0 ✔ | 1/0/0 ✔ |
| S23 | 3 | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ | 0/3/0 | 0/3/0 | 3/0/0 ✔ | 3/0/0 ✔ |
| S24 | 0 | 0/0/0 ✔ | 0/0/0 ✔ | 0/0/0 ✔ | 0/0/0 ✔ | 0/0/0 ✔ | 0/0/0 ✔ | 0/0/0 ✔ |
| S25 | 3 | 3/0/0 ✔ | 3/0/0 ✔ | 3/0/0 ✔ | 0/3/0 | 0/3/0 | 3/0/0 ✔ | 3/0/0 ✔ |
| B9 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| B10 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| B11 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| B12 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |

| Method | keys TP/FN/FP | samples with exactly the right keys | prompts TP/FN/FP | samples that 'work' |
|---|---|---|---|---|
| YARA keys | 12/0/0 | 9 of 9 | - | - |
| strings+regex | 12/0/0 | 9 of 9 | 15/3/12 | 9 of 9 |
| FLOSS+regex | 12/0/0 | 9 of 9 | 15/3/12 | 9 of 9 |
| IDA | 4/8/0 | 5 of 9 | 14/4/0 | 4 of 9 |
| IDA+decoders | 4/8/0 | 5 of 9 | 14/4/0 | 4 of 9 |
| dynamic | 12/0/0 | 9 of 9 | 16/2/2 | 9 of 9 |
| static+dynamic | 12/0/0 | 9 of 9 | 17/1/2 | 9 of 9 |

## ROUND 4 S26-S30 + B13-B15, -O0 (blind)

| Sample | sent keys | YARA keys | strings+regex | FLOSS+regex | IDA | IDA+decoders | dynamic | static+dynamic |
|---|---|---|---|---|---|---|---|---|
| S26 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S27 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S28 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| S29 | 1 | 0/1/0 | 0/1/0 | 0/1/0 | 0/1/0 | 0/1/0 | 1/0/0 ✔ | 1/0/0 ✔ |
| S30 | 1 | 0/1/1 | 0/1/1 | 0/1/1 | 0/1/1 | 0/1/1 | 1/0/0 ✔ | 1/0/1 |
| B13 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| B14 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| B15 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |

| Method | keys TP/FN/FP | samples with exactly the right keys | prompts TP/FN/FP | samples that 'work' |
|---|---|---|---|---|
| YARA keys | 6/2/1 | 6 of 8 | - | - |
| strings+regex | 6/2/1 | 6 of 8 | 6/11/1 | 5 of 8 |
| FLOSS+regex | 6/2/1 | 6 of 8 | 6/11/1 | 5 of 8 |
| IDA | 6/2/1 | 6 of 8 | 8/9/1 | 6 of 8 |
| IDA+decoders | 6/2/1 | 6 of 8 | 8/9/1 | 6 of 8 |
| dynamic | 8/0/0 | 8 of 8 | 13/4/1 | 7 of 8 |
| static+dynamic | 8/0/1 | 7 of 8 | 14/3/2 | 7 of 8 |

## ROUND 4 at -O2 -s (blind)

| Sample | sent keys | YARA keys | strings+regex | FLOSS+regex | IDA | IDA+decoders | dynamic | static+dynamic |
|---|---|---|---|---|---|---|---|---|
| S26 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 0/1/0 | 0/1/0 | 1/0/0 ✔ | 1/0/0 ✔ |
| S27 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 0/1/0 | 0/1/0 | 1/0/0 ✔ | 1/0/0 ✔ |
| S28 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 0/1/0 | 0/1/0 | 1/0/0 ✔ | 1/0/0 ✔ |
| S29 | 1 | 0/1/0 | 0/1/0 | 1/0/0 ✔ | 0/1/0 | 0/1/0 | 1/0/0 ✔ | 1/0/0 ✔ |
| S30 | 1 | 0/1/1 | 0/1/1 | 0/1/1 | 0/1/1 | 0/1/1 | 1/0/0 ✔ | 1/0/1 |
| B13 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |
| B14 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 0/1/0 | 0/1/0 | 1/0/0 ✔ | 1/0/0 ✔ |
| B15 | 1 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ |

| Method | keys TP/FN/FP | samples with exactly the right keys | prompts TP/FN/FP | samples that 'work' |
|---|---|---|---|---|
| YARA keys | 6/2/1 | 6 of 8 | - | - |
| strings+regex | 6/2/1 | 6 of 8 | 6/11/1 | 6 of 8 |
| FLOSS+regex | 7/1/1 | 7 of 8 | 6/11/1 | 7 of 8 |
| IDA | 2/6/1 | 2 of 8 | 5/12/1 | 1 of 8 |
| IDA+decoders | 2/6/1 | 2 of 8 | 5/12/1 | 1 of 8 |
| dynamic | 8/0/0 | 8 of 8 | 13/4/1 | 7 of 8 |
| static+dynamic | 8/0/1 | 7 of 8 | 14/3/2 | 7 of 8 |


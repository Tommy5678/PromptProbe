# Extraction scores vs ground truth

Cells are TP/FN/FP.

## core samples (S1, S2, S3, S4, S5, S6)

### baseline_strings

| Sample | keys sent (TP/FN/FP) | decoys reported as sent | hosts | endpoints | models | prompts | works? |
|---|---|---|---|---|---|---|---|
| S1 | 1/0/0 | 0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/1 | **yes** |
| S2 | 1/0/0 | 0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/1 | **yes** |
| S3 | 0/1/0 | 0 | 0/1/0 | 0/1/0 | 1/0/0 | 1/1/1 | no |
| S4 | 1/0/3 | 3 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/1 | no |
| S5 | 2/0/0 | 0 | 2/0/0 | 2/0/0 | 2/0/0 | 1/1/0 | **yes** |
| S6 | 0/1/0 | 0 | 1/0/0 | 1/0/0 | 1/0/0 | 1/1/2 | no |

**baseline_strings (core): works on 3 of 6 samples.**

### promptprobe

| Sample | keys sent (TP/FN/FP) | decoys reported as sent | hosts | endpoints | models | prompts | works? |
|---|---|---|---|---|---|---|---|
| S1 | 1/0/0 | 0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |
| S2 | 1/0/0 | 0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |
| S3 | 1/0/0 | 0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |
| S4 | 1/0/0 | 0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |
| S5 | 2/0/0 | 0 | 2/0/0 | 2/0/0 | 2/0/0 | 2/0/0 | **yes** |
| S6 | 1/0/0 | 0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |

**promptprobe (core): works on 6 of 6 samples.**

## limits samples (S7, S8, S9, S10)

### baseline_strings

| Sample | keys sent (TP/FN/FP) | decoys reported as sent | hosts | endpoints | models | prompts | works? |
|---|---|---|---|---|---|---|---|
| S7 | 1/0/0 | 0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/1 | **yes** |
| S8 | 1/0/0 | 0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/1 | **yes** |
| S9 | 1/0/0 | 0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/1 | **yes** |
| S10 | 1/0/0 | 0 | 1/0/0 | 1/0/0 | 1/0/0 | 1/1/1 | **yes** |

**baseline_strings (limits): works on 4 of 4 samples.**

### promptprobe

| Sample | keys sent (TP/FN/FP) | decoys reported as sent | hosts | endpoints | models | prompts | works? |
|---|---|---|---|---|---|---|---|
| S7 | 1/0/0 | 0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |
| S8 | 1/0/0 | 0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |
| S9 | 1/0/0 | 0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |
| S10 | 1/0/0 | 0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |

**promptprobe (limits): works on 4 of 4 samples.**

## Totals (precision / recall per field)

| Group | Method | Field | TP | FN | FP | Precision | Recall |
|---|---|---|---|---|---|---|---|
| core | baseline_strings | endpoints | 6 | 1 | 0 | 1.00 | 0.86 |
| core | baseline_strings | hosts | 6 | 1 | 0 | 1.00 | 0.86 |
| core | baseline_strings | keys_sent | 5 | 2 | 3 | 0.62 | 0.71 |
| core | baseline_strings | models | 7 | 0 | 0 | 1.00 | 1.00 |
| core | baseline_strings | prompts | 9 | 3 | 6 | 0.60 | 0.75 |
| core | promptprobe | endpoints | 7 | 0 | 0 | 1.00 | 1.00 |
| core | promptprobe | hosts | 7 | 0 | 0 | 1.00 | 1.00 |
| core | promptprobe | keys_sent | 7 | 0 | 0 | 1.00 | 1.00 |
| core | promptprobe | models | 7 | 0 | 0 | 1.00 | 1.00 |
| core | promptprobe | prompts | 12 | 0 | 0 | 1.00 | 1.00 |
| limits | baseline_strings | endpoints | 4 | 0 | 0 | 1.00 | 1.00 |
| limits | baseline_strings | hosts | 4 | 0 | 0 | 1.00 | 1.00 |
| limits | baseline_strings | keys_sent | 4 | 0 | 0 | 1.00 | 1.00 |
| limits | baseline_strings | models | 4 | 0 | 0 | 1.00 | 1.00 |
| limits | baseline_strings | prompts | 7 | 1 | 4 | 0.64 | 0.88 |
| limits | promptprobe | endpoints | 4 | 0 | 0 | 1.00 | 1.00 |
| limits | promptprobe | hosts | 4 | 0 | 0 | 1.00 | 1.00 |
| limits | promptprobe | keys_sent | 4 | 0 | 0 | 1.00 | 1.00 |
| limits | promptprobe | models | 4 | 0 | 0 | 1.00 | 1.00 |
| limits | promptprobe | prompts | 8 | 0 | 0 | 1.00 | 1.00 |

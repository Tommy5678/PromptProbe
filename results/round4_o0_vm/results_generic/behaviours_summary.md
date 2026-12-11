| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |
|---|---|---|---|---|---|---|---|
| B13 | 14 | 0 | 1 |  | True | True | file_write:explanation.txt |
| B14 | 14 | 0 | 0 |  | True | True |  |
| B15 | 14 | 0 | 1 |  | True | True | file_write:healthcheck.log |
| S26 | 14 | 0 | 0 |  | True | False |  |
| S27 | 14 | 0 | 0 |  | True | True |  |
| S28 | 14 | 0 | 0 |  | True | True |  |
| S29 | 14 | 0 | 1 |  | True | True | process:calc.exe |
| S30 | 14 | 0 | 0 |  | True | True |  |

Total distinct behaviours: baseline 0, PromptProbe 3.

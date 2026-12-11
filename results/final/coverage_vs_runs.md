| Strategy | k=1 | k=2 | k=5 | k=10 | k=20 | k=80 |
|---|---|---|---|---|---|---|
| revoked key (normal sandbox) | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| generic answers (empty, refusal, NONE, junk) | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| Stage 3 v1 (words from the binary) | 5.4 | 9.0 | 12.6 | 13.9 | 14.8 | 16.0 |
| Stage 3 v2 (+ words from the prompt) | 5.9 | 10.8 | 18.5 | 20.8 | 21.7 | 23.0 |
| hand-written by us (oracle) | 1.8 | 3.6 | 8.8 | 17.3 | 23.0 | 23.0 |

Median runs until all behaviours of a sample were seen (random order, '-' = never):

| Strategy | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Stage 3 v1 (words from the binary) | 2 | 34 | 2 | 2 | 2 | 5 | - | - | - | - |
| Stage 3 v2 (+ words from the prompt) | 3 | 37 | 3 | 3 | 3 | 5 | 3 | 6 | 5 | 4 |
| hand-written by us (oracle) | 10 | 12 | 10 | 10 | 8 | 11 | 11 | 10 | 10 | 11 |

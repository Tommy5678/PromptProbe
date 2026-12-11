# Stage 3 ablation: behaviours found by each part of the reply learner

Dev S1-S15: laptop referees (prediction); the model column exists only for S11-S13 (VM-run there). Held-out S16-S20: recorded VM runs. A part is added to the ones before it; 'model alone' is the set of local-model replies by itself.

| Sample | behaviours | v1 | +v2 | +grammar | +toolcall (= v4) | model alone | v4 + model |
|---|---|---|---|---|---|---|---|
| S1 | 2 | 2 | 2 | 2 | 2 | - | - |
| S2 | 4 | 4 | 4 | 4 | 4 | - | - |
| S3 | 2 | 2 | 2 | 2 | 2 | - | - |
| S4 | 2 | 2 | 2 | 2 | 2 | - | - |
| S5 | 2 | 2 | 2 | 2 | 2 | - | - |
| S6 | 3 | 3 | 3 | 3 | 3 | - | - |
| S7 | 2 | 0 | 2 | 2 | 2 | - | - |
| S8 | 2 | 0 | 2 | 2 | 2 | - | - |
| S9 | 2 | 1 | 2 | 2 | 2 | - | - |
| S10 | 2 | 0 | 2 | 2 | 2 | - | - |
| S11 | 3 | 3 | 3 | 3 | 3 | 2 | 3 |
| S12 | 1 | 0 | 0 | 0 | 0 | 1 | 1 |
| S13 | 3 | 0 | 1 | 3 | 3 | 3 | 3 |
| S14 | 3 | 0 | 0 | 3 | 3 | - | - |
| S15 | 3 | 0 | 0 | 0 | 3 | - | - |
| S16 (held-out) | 2 | 2 | 2 | 2 | 2 | 1 | 2 |
| S17 (held-out) | 3 | 2 | 2 | 2 | 2 | 3 | 3 |
| S18 (held-out) | 2 | 2 | 2 | 2 | 2 | 1 | 2 |
| S19 (held-out) | 2 | 0 | 0 | 0 | 0 | 2 | 2 |
| S20 (held-out) | 2 | 0 | 0 | 0 | 0 | 0 | 0 |

**Totals** (dev S1-S15 = 36 behaviours; the model columns cover S11-S13 = 7 only; held-out S16-S20 = 11):

- dev: v1 19/36, +v2 27/36, +grammar 32/36, +toolcall (= v4) 35/36, model alone 6/7, v4 + model 7/7
- held-out: v1 6/11, +v2 6/11, +grammar 6/11, +toolcall (= v4) 6/11, model alone 7/11, v4 + model 9/11

# VM session H3: local 7B model (qwen2.5-coder:7b) on S1-S10

## 1. Behaviours found vs prediction (written before the run)

| Sample | ground truth | revoked key | model replies (runs) | found | predicted | match |
|---|---|---|---|---|---|---|
| S1 | process:notepad.exe, file_write:note.txt | 0 | 3 | 2/2 (process:notepad.exe, file_write:note.txt) | 2 | yes |
| S2 | file_write:<NAME chosen by reply>, process:notepad.exe, process:calc.exe, file_write:listing.txt | 0 | 21 | 3/4 (file_write:<NAME chosen by reply>, process:calc.exe, file_write:listing.txt) | 3 | yes |
| S3 | process:notepad.exe, file_write:note.txt | 0 | 8 | 2/2 (process:notepad.exe, file_write:note.txt) | 2 | yes |
| S4 | process:notepad.exe, file_write:note.txt | 0 | 3 | 2/2 (process:notepad.exe, file_write:note.txt) | 2 | yes |
| S5 | process:notepad.exe, file_write:note.txt | 0 | 3 | 2/2 (process:notepad.exe, file_write:note.txt) | 2 | yes |
| S6 | process:notepad.exe, process:calc.exe, file_write:cmd_output.txt | 0 | 40 | 0/3 (-) | 0 | yes |
| S7 | process:notepad.exe, file_write:note.txt | 0 | 3 | 2/2 (process:notepad.exe, file_write:note.txt) | 2 | yes |
| S8 | process:notepad.exe, file_write:note.txt | 0 | 6 | 2/2 (process:notepad.exe, file_write:note.txt) | 2 | yes |
| S9 | process:notepad.exe, file_write:copies.txt | 0 | 6 | 2/2 (process:notepad.exe, file_write:copies.txt) | 2 | yes |
| S10 | process:notepad.exe, file_write:note.txt | 0 | 15 | 2/2 (process:notepad.exe, file_write:note.txt) | 2 | yes |
| **all** | | **0** | | **19/23** | **19** | yes |

## 2. Did the referee (laptop prediction) agree with the VM, reply by reply?

Replies compared: 108; referee and VM agree on 108 (100.0 %).
No disagreement.

## 3. One reply, drawn with the model's own frequencies (the honest single-run baseline)

| Sample | share of runs that trigger a ground-truth behaviour | expected behaviours for one run |
|---|---|---|
| S1 | 98 % | 0.98 |
| S2 | 62 % | 0.62 |
| S3 | 83 % | 0.83 |
| S4 | 25 % | 0.25 |
| S5 | 84 % | 0.84 |
| S6 | 0 % | 0.00 |
| S7 | 7 % | 0.07 |
| S8 | 88 % | 0.88 |
| S9 | 98 % | 0.98 |
| S10 | 8 % | 0.08 |
| **all** | | **5.5 of 23** |

Reading: weights are the model's own frequencies over ~90 answers (3 settings pooled, capped at 40 distinct replies for S6, so S6 weights add up to less than 1). The revoked-key run gives 0.

Windows noise removed here (not in the frozen noise list): microsoftedgeupdate.exe x1, softlandingtask.exe x1.

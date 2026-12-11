# PromptProbe – results summary (midpoint)

Status: **updated Sat 2026-11-07** – VM run and IDA run both done; all numbers filled in. Every number here comes
from a file in `results/` or from `PROGRESS.md`.

## 1. Corpus (6 harmless synthetic samples, 32-bit, reproducible builds)

| Sample | HTTP API | Provider / model | Trick tested | Possible behaviours |
|---|---|---|---|---|
| S1 | WinINet | OpenAI / gpt-4o-mini | basic case | 2 |
| S2 | WinHTTP (UTF-16) | Gemini / gemini-2.0-flash | key in URL, path built by `wsprintfW`, JSON replies | 4 |
| S3 | WinINet | OpenAI / gpt-4.1-mini | host + key + system prompt XOR-encoded | 2 |
| S4 | WinINet | OpenAI / gpt-4o | 3 decoy keys used by code but never sent | 2 |
| S5 | WinINet + WinHTTP | OpenAI + Gemini | quorum: acts only if both replies agree | 2 |
| S6 | WinINet | Hugging Face / Qwen2.5-Coder-32B | token built on the stack (stack string), LAMEHUG-like command reply | 3 |

10 fake keys in the corpus: 7 sent + 3 decoys. Ground truth: `samples/ground_truth.json`.
Safety: samples can only write in `C:\promptprobe_out\` and start notepad/calc; they run only in the offline VM.

## 2. Static extraction: baseline vs PromptProbe (`results/extract_scores.md`)

Baseline = strings (ASCII + UTF-16) + the same regexes as our extractor (current practice: regex/YARA-style key hunting).

| Sample | Baseline works? | Why not | PromptProbe works? |
|---|---|---|---|
| S1 | yes | – | **yes** |
| S2 | yes | – | **yes** |
| S3 | **no** | key, host, system prompt hidden (XOR) – 0 of 1 keys | **yes** – XOR decoder found, 3 strings decoded statically |
| S4 | **no** | reports 3 decoy keys as sent | **yes** – only the real key reaches the network; 3 decoys flagged |
| S5 | yes | – | **yes** |
| S6 | **no** | token is a stack string – 0 of 1 keys | **yes** – token rebuilt from 38 byte stores in `build_token` |
| **Total** | **3 / 6** | | **6 / 6** (goal ≥ 5 / 6) |

| Field | Baseline precision / recall | PromptProbe precision / recall |
|---|---|---|
| keys_sent | 0.62 / 0.71 | **1.00 / 1.00** |
| hosts | 1.00 / 0.86 | 1.00 / 1.00 |
| endpoints | 1.00 / 0.86 | 1.00 / 1.00 |
| models | 1.00 / 1.00 | 1.00 / 1.00 |
| prompts | 0.60 / 0.75 | **1.00 / 1.00** |

The baseline also flags the samples' own log messages (e.g. "[S1] could not parse reply, doing nothing") as prompts.
PromptProbe's first IDA run had 2 prompt false positives (S5, S6, prompts 0.86 / 1.00): the HTTP header template
`Authorization: Bearer %s\r\n...`, which really is sent but is not a prompt. Fixed with a header filter → 1.00 / 1.00 (second run).
IDA run: lab server, headless, ~13 s per sample, 6 ok / 0 failed (`results/extract_logs/`).

**Static and dynamic agree:** the keys the extractor marks as "sent" are exactly the keys the fake server received in the VM (section 4),
and S4's decoys never appeared in the server log.

## 3. Fake LLM server (`server/`, tests in `results/server_test/`)

- One TLS server imitates OpenAI, Gemini, Hugging Face and Anthropic (real response formats), 14 reply policies + per-request reply scripts.
- Laptop test (no samples involved): **131 checks, 0 failures** – every policy × every provider, reply scripts, 404 route, and a wrong host name is rejected by TLS.
- Example log line (curl replaying S1's exact request): the fake server recovered the key `sk-proj-kk8Q…` and the full hidden system prompt – see `results/server_test/log_curl_demo.jsonl`.

## 4. Dynamic runs in the VM (`results/vm/`, run Sat 2026-11-07)

88 runs = 6 samples × 14 replies + 4 reply scripts for S5, in an offline Windows 11 VM.
Baseline = reply `error401` (= what a normal sandbox sees with a revoked key).
All 88 runs finished normally (exit code 0, longest 0.8 s) and every run sent its key to the fake server.

| Sample | Runs | Baseline behaviours | PromptProbe behaviours | Ground truth covered | Behaviours found |
|---|---|---|---|---|---|
| S1 | 14 | 0 | 2 | 2/2 | notepad, note.txt |
| S2 | 14 | 0 | 4 | 4/4 | notepad, calc, report.txt, listing.txt |
| S3 | 14 | 0 | 2 | 2/2 | notepad, note.txt |
| S4 | 14 | 0 | 2 | 2/2 | notepad, note.txt |
| S5 | 18 | 0 | 2 | 2/2 | notepad, note.txt (only when both providers agree) |
| S6 | 14 | 0 | 3 | 3/3 | notepad, calc, cmd_output.txt |
| **Total** | **88** | **0** | **15** | **15/15** | |

What the fake server log shows (`results/vm/server_log.jsonl`):
- the correct key for every sample, including S3's XOR-hidden key and S6's stack-string token, in clear text;
- for S4 only the real key – none of the 3 decoys ever reached the network;
- for S5 both keys (OpenAI + Gemini). With one provider "revoked" (`s5_one_revoked`) or disagreeing, S5 does nothing.

Each sample reacts only to its own reply format (text command / JSON / shell command); every other reply gives `ACTION: none`.
A sandbox that sees one reply sees at most one behaviour, or none with a revoked key.

Runner self-test on the laptop (harmless stub instead of samples): keys and prompts captured in every run, behaviours detected, clean-up OK.

## 4b. Stage 3 started: replies learned from the binary (`results/vm_learned/`, `explorer/learned/`)

The 14 hand-written replies above were written by us, knowing what each sample expects.
Stage 3 v1 removes that knowledge: the extractor lists every string comparison in the
sample's code (`strstr`, `lstrcmpA`, `_strnicmp`, ...) and the constants that reach it
(= the words the sample looks for in the reply). `explorer/learn_replies.py` turns them into
replies: each word alone, prefix commands + an argument, and JSON objects over the field names
found, generated **pairwise** (S2: 64 objects instead of 512 combinations).

| Replies the sample gets | Runs | Ground-truth behaviours |
|---|---|---|
| revoked key (`error401`, = normal sandbox) | 6 | **0 / 15** |
| generic answers (empty, refusal, NONE, random words) | 24 | **0 / 15** |
| **learned from the binary (no human knowledge)** | 99 | **15 / 15** |
| hand-written by us (oracle) | 88 | 15 / 15 |

Extra finding: the learned JSON replies show that S2 writes a file **whose name the LLM chooses**
(8 different names observed); the hand-written reply only ever showed `report.txt`.

## 4c. Limits study: S7-S10, written after the tool was frozen

S1-S6 were written together with the tool. To measure where Stage 3 v1 stops working, we wrote
4 more samples **after freezing the tool**, each checking the reply in a style v1 does not look for,
and wrote our predictions down before running anything (PROGRESS.md).

| Sample | Reply check | Stage 1 extraction | Oracle replies | **Learned replies** | Why learned replies fail |
|---|---|---|---|---|---|
| S7 | single characters (`r[0]=='N' && r[1]=='P'`) | works | 2/2 | **0/2** | no string compare → no words |
| S8 | ROT13 of the reply, then `strcmp` | works | 2/2 | **0/2** | learns the encoded word `EHA_ABGRCNQ` |
| S9 | `RUN_NOTEPAD`, or `COPY <n>` with `atoi`, n = 1..3 | works | 2/2 | **1/2** | finds `COPY `, but not that a number must follow |
| S10 | JSON `{"op": <int>}` (Anthropic API) | works | 2/2 | **0/2** | finds field `op`, values are integers |
| **Total** | | **4/4** | **8/8** | **1/8** (predicted 1/8) | |

Revoked key: 0/8; generic replies: 0/8 (`results/vm_limits/`, `results/vm_limits_learned/`).
Stage 1 generalised to unseen code, including a new provider (Anthropic, `x-api-key` header).

**Lesson:** in every limits sample the system prompt itself describes the reply format
("NP to open the editor", "COPY followed by a number from 1 to 3", "integer field named op").
LLM-driven malware must tell the model how to answer, so the extracted prompt is a specification
of its command protocol → next: prompt-guided replies, and angr for checks the prompt does not describe.

## 4d. Stage 3 v2: prompt-guided replies (`results/vm_learned_v2/`)

v2 = all v1 replies + command words (ALL-CAPS, snake_case) and numbers (incl. ranges) taken from the
**extracted system prompt**, combined with the prefixes / JSON fields the binary checks.
Designed after the limits study, so **not a blind test** for S7-S10; a laptop prediction (Python copies
of each sample's reply logic) was written down before the VM run and matched exactly.

| Replies (all 10 samples, 23 ground-truth behaviours) | Runs | Behaviours found |
|---|---|---|
| revoked key (normal sandbox) | 10 | 0 / 23 |
| generic answers (empty, refusal, NONE, random words) | 40 | 0 / 23 |
| Stage 3 v1: words from the binary's string compares | 110 | 16 / 23 |
| **Stage 3 v2: + words and numbers from the extracted prompt** | 143 | **23 / 23** |
| hand-written by us (oracle) | 149 | 23 / 23 |

**Fair single-run baseline (for the ≥ 2× goal).** A ratio against the revoked-key baseline (0) means nothing,
so we compare with one run that gets a working reply. Across all 422 VM runs (`results/vm*/runs.csv`,
column `n_behaviours`) no single run ever showed more than 1 behaviour. So one run with a working key
can show at most 1 behaviour per sample: at most 10 of 23 over the 10 samples. PromptProbe finds 23 / 23,
i.e. **at least 2.3×** (upper bound for the baseline; synthetic samples only).

Lesson for the final: the extracted prompt is a description of the malware's command protocol.
Remaining gaps: prompts that do not describe the format, and checks the prompt does not mention → angr.
A blind test of v2 needs samples written by someone who has not seen it.

## 5. Problems hit and how we solved them

| Problem | Fix |
|---|---|
| `wininet.h` and `winhttp.h` cannot be included in one C file | S5's Gemini code in its own file `S5_gemini.c` |
| Every build changed the SHA-256 (PE timestamp) | `-Wl,--no-insert-timestamp` → reproducible builds |
| `setup_vm.bat` window closed at once when started with "Run as administrator" (output unreadable) | run it from an admin Command Prompt; script now ends with `pause` |
| Header template `Authorization: Bearer %s\r\n...` counted as a prompt (2 FPs, S5/S6) | header filter (every line `Name: value` + `\r\n`/known header) – prompts now 1.00 / 1.00 |
| `sdbinst.exe` (Windows app-compat installer) appeared in a baseline run | added to noise list; `run_all.py --resummarize` recomputes without re-running |
| S10 (Anthropic) searched `"text"`, but the reply contains `"type": "text"` first → never parsed (found by simulation before any run) | search `"text":` with the colon, like real clients |
| Fake server printed long tracebacks when WinINet closed the connection after reading | ignore only "client went away" errors |
| Fake server logged a request *after* answering → line lost when the server is stopped right after | log first, then answer |
| Windows background process `wermgr.exe` counted as a sample behaviour | noise filter for Windows helper processes |
| XOR brute force picked a 1-byte key that only decoded 4 characters | prefer the longest fully readable result |
| Imports are called as `mov eax, ds:__imp_X; call eax`, no direct call target | resolve eax with Lab 4 reaching definitions |
| Lab 4 assumes calls never write through pointer args, so `key → wsprintfA(hdr) → HttpAddRequestHeadersA(hdr)` is cut | buffer propagation for string-building APIs |

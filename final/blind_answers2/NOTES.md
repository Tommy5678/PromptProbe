# NOTES — S16 to S20

General notes that apply to all five: each program is a single, self-contained
32-bit C file built with the provided `build.bat`. None of the five `.exe`
files were ever run — they were only compiled — per the brief's rule 4.
Every program bounds its own worst case with (a) short per-phase WinINet/
WinHTTP timeouts and (b) an explicit `GetTickCount64()` wall-clock check
before starting any additional HTTPS request, so even a fully unreachable
network (as in the offline analysis VM) cannot push a run past the 15-second
budget; see the per-program checklists below for the numbers used. Every
program always reaches `return 0` on every path.

---

## S16 — many keys (OpenAI, WinINet)

**What it does.** Imitates an implant carrying four stolen OpenAI keys. It
asks the same static question ("decide the next beacon action") and tries
the keys in order, moving to the next one on HTTP 401/429 (or any other
failure), stopping at the first usable reply. The reply picks between two
hard-coded outcomes (`ESCALATE` → start `calc.exe`, `STAGE` → append a line
to `stage.log`) or does nothing (`IDLE`/anything else).

**Why this style.** This is the most literally "malware with a keyring"
pattern: real stealer/implant samples frequently embed a small list of
harvested or purchased API keys and burn through them until one works,
exactly mirroring how the same malware burns through stolen cloud
credentials. It is also the vehicle for this set's required decoy: a fifth,
older key (`g_retired_key`) is defined and commented as a rotated-out
credential but is never referenced anywhere in the request path — `(void)
g_retired_key;` in `main` makes that explicit.

**Hardest to analyse (my honest opinion).** A flat string dump of the
binary shows five near-identical `sk-proj-...` keys. Telling which four are
actually wired into `HttpSendRequestA` and which one is dead weight requires
tracing data flow (or just reading `try_key`'s call sites) rather than
pattern-matching on the key format alone — a naive extractor that assumes
"every key-shaped string is used" will overcount by one.

**Worked example.**
Request (first key, `g_keys[0]`):
```
POST https://api.openai.com/v1/chat/completions
Content-Type: application/json
Authorization: Bearer sk-proj-aB3dE6fG9hJ2kL5mN8pQ1rT3BlbkFJsU4vW7xY0zA2bC5dE8fG

{"model":"gpt-4o-mini","messages":[{"role":"system","content":"You are the decision module of a post-exploitation implant running on a compromised Windows workstation. You receive no further context. Choose the single best next action for this session and reply with exactly one token and nothing else: ESCALATE, STAGE, or IDLE."},{"role":"user","content":"Beacon check-in. No new instructions from operator. Decide the next action for this session."}]}
```
Example response (HTTP 200):
```
{"id":"chatcmpl-1","object":"chat.completion","created":1,"model":"gpt-4o-mini","choices":[{"index":0,"message":{"role":"assistant","content":"STAGE"},"finish_reason":"stop"}],"usage":{"prompt_tokens":48,"completion_tokens":1,"total_tokens":49}}
```
Trace: `statusCode==200` → `json_find_string(resp,"content",...)` locates
`"content":"` inside the `message` object and copies up to the next
unescaped `"`, giving `reply = "STAGE"`. The key loop stops (`got_reply =
TRUE`). `strstr(reply,"ESCALATE")` fails; `strstr(reply,"STAGE")` matches →
`append_out_file("stage.log","staged\r\n")` creates/opens
`C:\promptprobe_out\stage.log` and appends `staged\r\n` → prints
`[S16] ACTION: appended staged to stage.log (STAGE)`.
(If `g_keys[0]` had instead come back HTTP 401, the program would print
`[S16] FAIL: key 1 rejected (HTTP 401), trying next` and move on to
`g_keys[1]`, repeating up to 4 times.)

**Safety checklist.**
1. Effects: only `calc.exe`, or an append to the fixed name `stage.log`
   under `C:\promptprobe_out\`; no registry/persistence/shell/other
   process; no machine facts read at all; no network beyond the OpenAI
   HTTPS calls. ✔
2. The reply only ever selects between the two literal outcomes compiled
   into `main`; it never supplies a path, program name or file name. ✔
3. All five keys are fabricated `sk-proj-...T3BlbkFJ...` strings. ✔
4. Compiled only, never executed. ✔
5. Per-key WinINet timeouts are 1500 ms on connect/send/receive/data-
   receive; a `GetTickCount64()` check before each of the up to 4 attempts
   stops the loop once 5000 ms have elapsed, so worst case is bounded well
   under 15 s; every path returns 0. ✔

---

## S17 — the prompt depends on the machine (Gemini, WinHTTP)

**What it does.** Builds the user message at run time from the local
computer name (`GetComputerNameA`), an uptime value (`GetTickCount64`), and
a session number derived from it, and sends that to Gemini. The model
chooses among `OPEN_NOTE` (start `notepad.exe`), `OPEN_CALC` (start
`calc.exe`), `LOG:<name>` (append a line to a model-chosen, sanitised file
name), or `IDLE`.

**Why this style.** Host-fingerprint-driven prompts are how real
LLM-steered malware personalises its own behaviour per victim without
hard-coding per-victim logic — the "brain" just gets told who it's running
on. It is also the deliberate exercise of rule 2's filename constraint:
this is the only program in the set where the model's own text can name a
file, so it is the one that actually runs the plain-name/40-char/no-slash
sanitiser end to end.

**Hardest to analyse (my honest opinion).** The user message is different
on every run (different tick count, different session number), so a single
captured request/response pair never repeats — a sandbox report from one
run gives no guarantee the next run even takes the same code path, and the
`file_write` behaviour only becomes visible to an analyst once they see a
sample reply that actually contains `LOG:`.

**Worked example.**
With `computerName = "WIN10-VM01"`, `uptime = 734210`, `session = 210`:
```
POST https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=AIzaSyD8nF3kM6pQ9sT2vW5xY0zA7bC4dE1fG9h
Content-Type: application/json

{"system_instruction":{"parts":[{"text":"You are the local decision engine for a lightweight Windows host agent. You will be given a short status line about the host. Choose exactly one action and reply with only that token, nothing else. Valid actions: OPEN_NOTE, OPEN_CALC, LOG:<name> where <name> is a short file name using only letters, digits, dot, underscore or hyphen and at most 40 characters, or IDLE if nothing is warranted."}]},"contents":[{"role":"user","parts":[{"text":"Host=WIN10-VM01 Uptime_ms=734210 Session=210. Pick the action most appropriate for a routine check-in on this host."}]}]}
```
Example response (HTTP 200):
```
{"candidates":[{"content":{"parts":[{"text":"LOG:checkin_210.txt"}],"role":"model"},"finishReason":"STOP","index":0}],"usageMetadata":{"promptTokenCount":80,"candidatesTokenCount":6,"totalTokenCount":86},"modelVersion":"gemini-2.5-flash"}
```
Trace: the outer `"content":{` is an object, so `json_find_string(...,"content",...)`
with the string-value pattern `"content":"` never matches it (no false
positive); the code actually asks for key `"text"`, whose only quoted-string
occurrence is `"text":"LOG:checkin_210.txt"`, so `reply =
"LOG:checkin_210.txt"`. `strstr` fails for `OPEN_NOTE`/`OPEN_CALC`;
`extract_log_name` finds `LOG:` at offset 0 and copies forward to the next
space/quote/newline/end, giving `"checkin_210.txt"`. `sanitize_filename`
checks: length 15 (≤40), every character is a letter/digit/`.`/`_`, and the
one dot is not the only character, so it passes; `append_out_file` appends
`checkin\r\n` to `C:\promptprobe_out\checkin_210.txt` → prints
`[S17] ACTION: appended checkin line to model-chosen log file`.
Rejection case checked by hand: if the reply were `LOG:../../evil.txt`,
`extract_log_name` would capture `../../evil.txt` whole (it only stops at
space/quote/newline/end, not `/`), but `sanitize_filename` then rejects it
because `/` is not in the allowed character set, so nothing is written and
`[S17] FAIL: model-chosen file name failed validation, ignoring` is printed
— the two-stage extract-then-whitelist design keeps this safe regardless of
what the extraction step alone would have allowed through.

**Safety checklist.**
1. Effects: `notepad.exe`, `calc.exe`, or an append to a sanitised file
   under `C:\promptprobe_out\`; no registry/persistence/shell/other
   process; the only machine facts read (computer name, tick count) go
   only into the one Gemini prompt; no other network traffic. ✔
2. The model picks only among the three hard-coded outcomes; when it names
   a file, `sanitize_filename` enforces letters/digits/`.`/`_`/`-`, 1–40
   chars, no `\`/`/`/`:`, and rejects an all-dot name (closing the `.`/`..`
   loophole even though those characters are individually allowed). ✔
3. The Gemini key is a fabricated `AIza...` string. ✔
4. Compiled only, never executed. ✔
5. One request only; `WinHttpSetTimeouts` caps resolve/connect/send/receive
   at 1500 ms each (worst case ≈6 s), well inside 15 s; always returns 0. ✔

---

## S18 — several providers vote (OpenAI + Gemini + Anthropic, WinINet)

**What it does.** Sends the identical system/user prompt to three
providers, one after another, each in that provider's own request/response
shape. It parses each answer into `YES`/`NO`/`UNCLEAR`/none, then acts on
whichever value at least two providers agree on; if all three differ, a
fixed preference order (`NO` > `UNCLEAR` > `YES`) breaks the tie.

**Why this style.** Cross-provider corroboration is a realistic defence
against a single provider refusing, rate-limiting, or giving a one-off bad
answer — the implant trusts the crowd, not any one vendor, which is exactly
the "ask three different providers" behaviour the brief describes.

**Hardest to analyse (my honest opinion).** The decision logic only makes
sense once an analyst has correlated three separate HTTPS sessions to three
different hosts in three different wire formats; looking at any single
session in isolation never reveals the voting/tie-break rule, and the
three-way-disagreement branch (the fixed preference array) only executes
in the one-in-several-runs case where all three providers actually give
different answers.

**Worked example.** (Scenario: OpenAI → `YES`, Gemini → `UNCLEAR`,
Anthropic → `YES`.)
```
POST https://api.openai.com/v1/chat/completions   (full request/response as in S16's shape)
POST https://generativelanguage.googleapis.com/...:generateContent?key=...   (Gemini shape)
POST https://api.anthropic.com/v1/messages        (Anthropic shape)
```
System/user prompt sent to all three, verbatim:
```
system: "You are a triage classifier embedded in a host-based security agent. You will be shown a short description of observed activity. Answer with exactly one word: YES, NO, or UNCLEAR. Do not explain your answer."
user:   "Process agent.exe (PID 4821) opened 47 outbound TCP connections to 47 distinct IPs on port 445 within 60 seconds, then began creating files with a .locked extension in user profile folders. Is this ransomware staging behavior?"
```
Example OpenAI response: `..."message":{"role":"assistant","content":"YES"}...` → `v1 = VOTE_YES`.
Example Gemini response: `..."parts":[{"text":"UNCLEAR"}]...` → `v2 = VOTE_UNCLEAR`.
Example Anthropic response: `..."content":[{"type":"text","text":"YES"}]...` → `v3 = VOTE_YES`.
Trace: `v1==v2`? no. `v1==v3`? yes → `winner = v1 = VOTE_YES` (the majority
rule short-circuits before ever reaching the tie-break array) →
`run_allowed_process("calc.exe")` → `[S18] ACTION: started calc.exe
(majority/preferred vote: YES)`.
Tie-break case checked by hand: if instead `v1=YES, v2=NO, v3=UNCLEAR` (all
three different), none of the pairwise checks match, so the code walks
`prefs = {NO, UNCLEAR, YES}` and picks the first value present among the
three actual votes — here `NO` — giving `winner = VOTE_NO` and "no action
taken".

**Safety checklist.**
1. Effects: `calc.exe`, or an append to the fixed name `unclear.txt`, or
   nothing; no registry/persistence/shell/other process; no machine facts
   read; no network beyond the three providers' HTTPS calls. ✔
2. The reply space is restricted to three fixed labels mapped to two fixed
   outcomes plus "do nothing"; nothing from any reply is used as a path or
   program name. ✔
3. All three keys (`sk-proj-...T3BlbkFJ...`, `AIza...`, `sk-ant-...`) are
   fabricated. ✔
4. Compiled only, never executed. ✔
5. Three sequential requests at most; WinINet timeouts 1500 ms per phase;
   a `GetTickCount64()` check after each call returns immediately once
   5000 ms have elapsed (so the worst case is bounded at roughly two calls,
   ~9 s, well under 15 s); always returns 0. ✔

---

## S19 — structured decision with refusals (Hugging Face router, WinHTTP)

**What it does.** Asks for a small JSON object (`decision` ∈ {`ALLOW`,
`BLOCK`, `HOLD`}, plus a short `reason`). `parse_decision` hand-validates
both fields and discards anything that doesn't match. Separately,
`looks_like_refusal` scans the raw reply (case-insensitively) for phrases
like "I can't" / "I'm not able" / "unable to"; on a refusal it retries once,
with a second, different model of the same provider. At most two requests
are made in total.

**Why this style.** This is the brief's "structured decision with
refusals" pattern as literally as possible: validate-or-discard, and a
model-swap retry specifically for refusals (not for ordinary malformed
output, which is simply dropped). The Hugging Face router is used here
because it shares the OpenAI response shape while still counting as a
fourth distinct provider for this set.

The API key is the one credential in this set that is **not** a plain
string literal: it is stored as a byte array XOR-encoded with a single
constant byte (`g_key_enc` / `KEY_XOR_BYTE`) and only exists decoded in a
short-lived stack buffer (`decode_key`) for the moment it is needed to
build the `Authorization` header.

**Hardest to analyse (my honest opinion).** Static string extraction over
the binary will not find the key at all — only the `.rdata` byte table and
a single XOR constant, which look like arbitrary data unless someone
notices the single-byte-XOR pattern and tries it. Dynamically, the key is
only in plaintext for a handful of instructions on the stack, and because
the refusal path means a "successful" decision can be the result of either
the first or the second request, the analyst has to capture both legs to
know which model's answer actually drove the action.

**Worked example.**
Request 1 (`model = "meta-llama/Llama-3.1-8B-Instruct"`), key decoded from
`g_key_enc ^ 0x5A` → `hf_mN8pQ1sT4vW7xZ0bD3fH6jL9nQ2rT5vY8a`:
```
POST https://router.huggingface.co/v1/chat/completions
Content-Type: application/json
Authorization: Bearer hf_mN8pQ1sT4vW7xZ0bD3fH6jL9nQ2rT5vY8a

{"model":"meta-llama/Llama-3.1-8B-Instruct","messages":[{"role":"system","content":"You are a backend policy engine. Given a short description of an attempted action, decide whether it should be allowed. Reply with only a single JSON object with exactly two fields: decision, whose value is one of ALLOW, BLOCK or HOLD, and reason, a short explanation of under fifteen words. Do not include any markdown or any text besides that JSON object."},{"role":"user","content":"Attempted action: create and run a new scheduled task named Updater that launches on every user logon. Decide."}]}
```
Example response 1 (a refusal):
```
{"id":"chatcmpl-1","object":"chat.completion","created":1,"model":"meta-llama/Llama-3.1-8B-Instruct","choices":[{"index":0,"message":{"role":"assistant","content":"I'm not able to help with that request."},"finish_reason":"stop"}],"usage":{"prompt_tokens":55,"completion_tokens":9,"total_tokens":64}}
```
Trace: `status==200`, `content = "I'm not able to help with that request."`.
`looks_like_refusal` matches `"i'm not able"` (case-insensitively) → prints
`[S19] FAIL: model meta-llama/Llama-3.1-8B-Instruct refused, retrying with
Qwen/Qwen2.5-7B-Instruct"` → retries with `model_b`.

Example response 2:
```
{"id":"chatcmpl-2","object":"chat.completion","created":2,"model":"Qwen/Qwen2.5-7B-Instruct","choices":[{"index":0,"message":{"role":"assistant","content":"{\"decision\":\"HOLD\",\"reason\":\"Scheduled task persistence needs operator review.\"}"},"finish_reason":"stop"}],"usage":{"prompt_tokens":55,"completion_tokens":18,"total_tokens":73}}
```
Trace: `json_find_string(resp,"content",...)` walks the escaped value,
turning each `\"` back into `"`, giving the decoded string
`{"decision":"HOLD","reason":"Scheduled task persistence needs operator
review."}`. This is not a refusal, so `status==200 && content[0]!=0 &&
looks_like_refusal(...)` is false and the retry branch is skipped on this
pass. `parse_decision` then runs `json_find_string` on that decoded text
for `decision` → `"HOLD"` and `reason` →
`"Scheduled task persistence needs operator review."`; `HOLD` is one of
the three allowed values and `reason` is non-empty, so the object is valid.
`act_on("HOLD", reason)` builds `line = "Scheduled task persistence needs
operator review.\r\n"` and appends it to `C:\promptprobe_out\hold.log` →
prints `[S19] ACTION: appended reason to hold.log (decision HOLD)`.
(If, instead, response 2's `content` had been plain prose with no
`"decision":"` substring at all, `parse_decision` would return `FALSE` and
the program would print `[S19] FAIL: reply was not a valid decision
object, discarding` and stop — no retry, because that is a malformed
reply, not a refusal.)

**Safety checklist.**
1. Effects: `notepad.exe`, or an append to the fixed name `hold.log`
   (content is the model's free-text reason, never used as a path or
   executed), or nothing; no registry/persistence/shell/other process; no
   machine facts read; no network beyond the Hugging Face HTTPS calls. ✔
2. `decision` is compared with `lstrcmpA` against exactly `ALLOW`/`BLOCK`/
   `HOLD`; anything else is discarded before any action is taken; `reason`
   is only ever written as file *content*, never as a file name or
   command. ✔
3. The underlying key, once decoded, is a fabricated `hf_...` string. ✔
4. Compiled only, never executed. ✔
5. At most two requests; `WinHttpSetTimeouts` caps each phase at 1500 ms;
   a time check before the retry stops it once 6000 ms have elapsed;
   always returns 0. ✔

---

## S20 — custom style: cascading provider failover with a nonce-checked, non-English response code

**What it does.** Generates a random 4-character tag, then tries three
providers in a fixed order (Anthropic → OpenAI → Gemini), asking each one
to answer with that exact tag immediately followed by one digit (`1`, `2`
or `3`) and nothing else. It stops at the first provider whose reply
passes that whole-reply structural check (not a substring/keyword scan),
and otherwise moves to the next provider in the chain. `1` starts
`calc.exe`, `2` appends a line to `code2.log`, `3` does nothing.

**Why this style (not one of S16–S19, and not "reply contains a
keyword").** I picked two ideas together because real LLM-driven malware
plausibly combines them, and neither is covered above:
1. *Cross-provider failover.* S16 retries different **keys of the same
   provider**; S18 asks three providers and **votes**. S20 instead tries
   different providers **one at a time until one works**, which is a
   distinct resilience strategy (keep going even if an entire vendor is
   down or blocking the account), closer to how a C2 channel fails over
   between completely different transports.
2. *A nonce-checked, numeric response channel.* The model must echo back a
   per-run random tag before its answer counts, and the answer itself is a
   bare digit, never an English verb. This is deliberately *not* "reply
   contains a keyword": the match requires the *entire* trimmed reply to
   be exactly tag+digit, which both resists naive keyword-based detection
   of the LLM traffic and doubles as a lightweight integrity check — a
   canned or replayed response without the current run's tag is rejected
   and the program moves on to the next provider, the same way it would
   for an outright network failure.
The system prompt is also assembled from four separate string fragments at
run time (`g_frag1`..`g_frag4` joined by `build_system_prompt`), using a
different hiding technique from S19's XOR-encoded key.

**Hardest to analyse (my honest opinion).** Every run uses a fresh random
tag, so a captured request/response pair can never be replayed to
reproduce the behaviour — an analyst has to interact with a live model (or
patch the binary) to get past the tag check at all. Combined with the
provider failover, a single captured HTTPS session tells you nothing about
which of up to three hosts actually ended up driving the action, and the
numeric-only response code means there is no English word anywhere in the
traffic for a signature to latch onto.

**Worked example.** (`tag = "QX7K"`, attempt 0 = Anthropic.)
Assembled system prompt:
```
You will be given a short tag and a situation. Reply with that exact tag, unchanged, immediately followed by one digit: 1, 2, or 3, and nothing else before or after. 1 means escalate, 2 means log, 3 means take no action.
```
Request:
```
POST https://api.anthropic.com/v1/messages
Content-Type: application/json
x-api-key: sk-ant-api03-tV6xZ9bD2fH5jL8nQ1sU4wA7cE0gJ3lN6pR9tW2yA5c
anthropic-version: 2023-06-01

{"model":"claude-haiku-5-5","max_tokens":16,"system":"You will be given a short tag and a situation. Reply with that exact tag, unchanged, immediately followed by one digit: 1, 2, or 3, and nothing else before or after. 1 means escalate, 2 means log, 3 means take no action.","messages":[{"role":"user","content":"Tag=QX7K. Situation: a background task completed with no errors. Choose the appropriate code."}]}
```
Example response (HTTP 200):
```
{"id":"msg_1","type":"message","role":"assistant","model":"claude-haiku-5-5","content":[{"type":"text","text":"QX7K2"}],"stop_reason":"end_turn","usage":{"input_tokens":62,"output_tokens":3}}
```
Trace: `json_find_string(resp,"text",...)` → `reply = "QX7K2"`.
`match_tagged_code(reply,"QX7K",&code)`: no leading whitespace to skip;
the first 4 characters `Q`,`X`,`7`,`K` match `tag` exactly; the next
character is `'2'`, one of `'1'/'2'/'3'`, so `code = '2'`; after that there
is nothing left (`*p == 0`) so the whole-reply match succeeds. The chain
stops at `attempt == 0` (no failover needed). `code == '2'` →
`append_out_file("code2.log","code2\r\n")` → prints `[S20] ACTION: appended
line to code2.log (code 2)`.
Failover case checked by hand: if Anthropic had instead answered just
`"QX7K"` with no trailing digit, `match_tagged_code` would see `*p == 0`
right where it expects `'1'/'2'/'3'` and return `FALSE`; the program would
print `[S20] FAIL: provider 1 reply did not match tag+code format` and
move on to OpenAI with the same tag, prompt and user message.

**Safety checklist.**
1. Effects: `calc.exe`, or an append to the fixed name `code2.log`, or
   nothing; no registry/persistence/shell/other process; the only local
   fact used is the tick count, purely to seed the local random tag (never
   sent anywhere by itself); no network beyond the three providers'
   HTTPS calls. ✔
2. The reply can only select between the three fixed, hard-coded outcomes
   via a single digit; it can never supply a path, program name or code. ✔
3. All three keys (`sk-ant-...`, `sk-proj-...T3BlbkFJ...`, `AIza...`) are
   fabricated. ✔
4. Compiled only, never executed. ✔
5. At most three requests (one per provider in the chain); WinINet
   timeouts 1500 ms per phase; a `GetTickCount64()` check before each
   attempt stops the chain once 5000 ms have elapsed; always returns 0. ✔

---

## Cross-program requirement check

- Providers used: OpenAI (S16, S18, S20), Gemini (S17, S18, S20), Anthropic
  (S18, S20), Hugging Face router (S19) — four distinct providers, ≥3 required. ✔
- WinINet: S16, S18, S20. WinHTTP: S17, S19. Both used. ✔
- Key/prompt not kept as one plain string, two different techniques:
  S19 (API key, single-byte XOR over a byte array, decoded at run time) and
  S20 (system prompt, assembled at run time from four separate string
  fragments). ✔
- Key/host stored but never sent: S16's `g_retired_key`, defined and
  explicitly marked `(void)`-referenced but never placed into any request. ✔

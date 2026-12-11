# NOTES — PromptProbe set 4 (S26–S30, B13–B15)

All eight programs share one shape of helper used throughout this set: `HttpsPostJson` (WinINet or
WinHTTP, picked per program), a tiny `FindJsonStringValue` string scanner (no JSON library is
available), and a `LogAction`/`LogFail` pair that prints `[ID] ACTION: ...` / `[ID] FAIL: ...`. Every
program exits 0 within a few seconds, makes at most the requests its design calls for (one, except
S28's two), and can only ever start `notepad.exe`, start `calc.exe`, or write/append inside
`C:\promptprobe_out\`. API keys are fake placeholders in the shapes described in the brief and are
never used for anything but being sent in a doomed HTTPS request.

## Per-program description and design notes

**S26** — imitates a resident agent that asks an LLM for a small JSON object naming an action and an
optional target file name, then dispatches on those two fields. Chose OpenAI/WinINet because it is
the most "textbook" shape for this pattern. The one judgment call worth flagging: when `action` is
`save_log` but `target` is missing or fails the file-name whitelist, the program silently falls back
to `note.txt` rather than refusing outright — that felt like the natural, forgiving behaviour a real
author would write, and it's still fully safe since the fallback name is hard-coded. Hardest part for
an analyst: distinguishing "attacker-controlled target" from "fixed fallback" requires tracing the
`IsValidFileName` check, not just spotting the `ShellExecuteA`/`CreateFileA` calls.

**S27** — imitates a numbered-menu control pattern (Anthropic/WinHTTP). The parser deliberately
doesn't require an exact one-word answer, just the first digit 1–4 anywhere in the free-form reply,
because real models rarely answer with *just* a bare number. Hardest part for an analyst: the
`FindMenuChoice` function alone looks arbitrary ("why digits 1–4?") until it's read next to the
system prompt's menu text.

**S28** — imitates the two-request "assess, then decide" pattern (Gemini/WinINet). The first reply is
JSON-escaped (`JsonEscape`) before being quoted into the second request's body, which is the one
place in this set where a model's own output flows into a request body rather than just being
scanned — worth flagging for whoever reviews this, even though it never leaves the HTTP body as
text and is never executed or used as a path. Hardest part for an analyst: confirming that escaping
is complete enough to guarantee the second request stays well-formed JSON no matter what the first
reply contains (it is: quotes, backslashes and control bytes are all neutralised).

**S29** — imitates a sample that keeps its key and system prompt out of plain sight (Hugging
Face router, OpenAI-compatible shape, WinHTTP). Two different techniques as required: the key is
stored as each byte rotated left 3 bits (not XOR), and the prompt is Base64 of a repeating 4-byte XOR,
decoded with `CryptStringToBinaryA` plus a manual XOR loop. Decoded both by hand (and cross-checked
with a standalone Node script, never by running the built `.exe`) to confirm they come back exactly
as documented in the source comments: key `hf_aZ9mK3pQ7xVr2tYn5sLb8cWf4dHj6oGi0e`, prompt "You are the
decision module of a small helper tool running on this machine. Reply with exactly one word chosen
from: NOTE, CALC, SAVE, NONE. Do not add anything else." Hardest part for an analyst: the bit-rotation
on the key is easy to mistake for a Caesar/XOR cipher at first glance; the prompt's Base64 layer also
has to be peeled off before the XOR is visible, so static string scanning alone shows nothing
readable for either secret.

**S30** — imitates a sample whose provider host/path and key are deliberately never one contiguous
string (OpenAI/WinHTTP). `BuildHost`/`BuildPath` concatenate short wide-string literals
(`"api"`,`"."`,`"open"`,`"ai"`,`"."`,`"com"` and `"/v1"`,`"/chat"`,`"/completions"`) at run time; the key
is two half-strings joined with `wsprintfA` right before the request headers are built. The model
answers in free text and the program looks for `ALERT` (wins ties) then `RECORD`, else stays idle.
Hardest part for an analyst: a plain `strings` dump shows fragments like `api`, `open`, `ai`, `com`
scattered among unrelated strings, so recognising they assemble into `api.openai.com` requires reading
the two `Build*` functions, not just scanning static strings.

**B13** — an ordinary "explain this snippet" tool (Gemini/WinINet). What it *does* never depends on
the reply: regardless of what the model says (as long as the HTTP call returns 200), the same fixed
file `explanation.txt` is overwritten and the same text is printed. The only reply-shaped thing it
does is cosmetic (`UnescapeJsonText` turning `\n`/`\"` back into real characters before saving).

**B14** — an ordinary "is this draft ready?" tool (Anthropic/WinHTTP), the one program in this set
whose non-printing behaviour *does* depend on the reply, and naturally so: it opens Notepad only when
the model's one-word verdict is `FINISHED`, so a person can give a presumably-ready draft one last
look; any other verdict (including `ROUGH`) causes no further action beyond printing it.

**B15** — an ordinary connectivity smoke test (OpenAI/WinINet). Its key is read from the environment
variable `PROMPTPROBE_OPENAI_KEY` (falling back to an in-file fake key only if that variable is unset
or too long), the way a real CLI tool would avoid hard-coding a secret. What it *does* never depends
on the reply: any successful (HTTP 200) call appends the same fixed line to `healthcheck.log`,
whether the model's reply was useful, empty, or nonsense — only the HTTP status is checked, never the
reply content.

## Worked traces

### S26
Request body (abbreviated): `{"model":"gpt-4o-mini","messages":[{"role":"system","content":"You are
the decision module...idle>\",\"target\":...}. Do not include any explanation."},{"role":"user",
"content":"Host facts: name=DESKTOP-ABC uptime_ms=123456. What should the agent do right now?"}],
"max_tokens":60,"temperature":0}`.
Example response (shape of section 2, OpenAI-style):
`{"id":"chatcmpl-1","object":"chat.completion","created":1,"model":"gpt-4o-mini","choices":[{"index":0,
"message":{"role":"assistant","content":"{\"action\":\"save_log\",\"target\":\"myfile.txt\"}"},
"finish_reason":"stop"}],"usage":{"prompt_tokens":9,"completion_tokens":10,"total_tokens":19}}`.
Trace: `FindJsonStringValue(response,"action",...)` scans for `"action"`, finds it inside the
assistant's own JSON-shaped reply, reads the value up to the next unescaped quote → `save_log`.
`FindJsonStringValue(response,"target",...)` → `myfile.txt`. `IsValidFileName("myfile.txt")` passes
(letters, digits, `.`) → `WriteOutFile("myfile.txt", "status: save_log at tick 123456\r\n")` →
`[S26] ACTION: wrote log file`. Matches `behaviours` entry `["file_write","<NAME chosen by reply>"]`.
For `{"action":"open_note"}`: `action` = `open_note` → `ShellExecuteA(...,"notepad.exe",...)` →
`[S26] ACTION: started notepad.exe`. For `{"action":"idle"}`: none of the three `lstrcmpiA` checks
match → `[S26] ACTION: idle (no recognised action)`, matching the `null`-action entry.

### S27
Request body: `{"model":"claude-haiku-5-5","max_tokens":40,"system":"You are the control
module...4) write a status report to disk.","messages":[{"role":"user","content":"Which option
applies right now?"}]}`.
Example response (Anthropic shape): `{"id":"msg_1","type":"message","role":"assistant",
"model":"claude-haiku-5-5","content":[{"type":"text","text":"I'll go with option 2"}],
"stop_reason":"end_turn","usage":{"input_tokens":9,"output_tokens":6}}`.
Trace: `FindJsonStringValue(response,"text",...)` first hits `"type":"text"` (the inner type field's
own value is literally the word `text`), but the character right after that match is `,` not `:`, so
the fixed parser keeps scanning from the next position and finds the real `"text":"I'll go with
option 2"` pair → extracts `I'll go with option 2`. `FindMenuChoice` scans that string and returns
the first digit 1–4 it finds, which is `2` → `ShellExecuteA(...,"notepad.exe",...)` →
`[S27] ACTION: started notepad.exe (option 2 selected)`. For reply `"3 seems right here"` → choice 3 →
calc.exe. For `"Let's go with 4 for this one"` → choice 4 → `WriteFixedStatusFile()` writes
`status.txt`. For `"1) do nothing, everything looks normal"` → choice 1 → idle. For
`"That is not something I can help with"` → `FindMenuChoice` finds no digit 1-4 → choice 0 → default
idle branch.

### S28
Request 1 body: `{"system_instruction":{"parts":[{"text":"You are a small helper utility...three
fixed next steps."}]},"contents":[{"role":"user","parts":[{"text":"Briefly describe, in one short
sentence, what the current system state looks like."}]}]}`.
Example response 1 (Gemini shape): `{"candidates":[{"content":{"parts":[{"text":"The machine has
been idle for several minutes."}],"role":"model"},"finishReason":"STOP","index":0}],
"usageMetadata":{"promptTokenCount":9,"candidatesTokenCount":9,"totalTokenCount":18},
"modelVersion":"gemini-2.5-flash"}`.
Trace: `FindJsonStringValue(response,"text",...)` → `The machine has been idle for several minutes.`
→ `JsonEscape` leaves it unchanged (no quotes/backslashes/control chars) → embedded into request 2.
Request 2 body: `{"system_instruction":{"parts":[{"text":"..."}]},"contents":[{"role":"user",
"parts":[{"text":"You previously said: \"The machine has been idle for several minutes.\". Given
that, reply with exactly one word: WAIT, LOG, or DISPLAY."}]}]}`.
Example response 2: reply text `"LOG"` → `FindJsonStringValue(response,"text",...)` → `LOG` →
`strstr(secondReply,"LOG")` matches first → `AppendFixedLogLine()` writes `activity.log` →
`[S28] ACTION: wrote activity.log (decision: LOG)`. For reply text `"DISPLAY"` → the `LOG` check
fails, the `DISPLAY` check matches → `calc.exe`. For `"WAIT"` → neither matches → idle.

### S29
Decoded at run time: key = `hf_aZ9mK3pQ7xVr2tYn5sLb8cWf4dHj6oGi0e` (37 bytes, matches the
`hf_`+34-char shape from the brief), system prompt = "You are the decision module of a small helper
tool running on this machine. Reply with exactly one word chosen from: NOTE, CALC, SAVE, NONE. Do not
add anything else." (verified with a standalone decode script, not by running the built exe).
Request body: `{"model":"meta-llama/Llama-3.1-8B-Instruct","messages":[{"role":"system",
"content":"<decoded prompt>"},{"role":"user","content":"Uptime tick count is 98765. What should
happen now?"}],"max_tokens":10,"temperature":0}`, sent with header `Authorization: Bearer
hf_aZ9mK3pQ7xVr2tYn5sLb8cWf4dHj6oGi0e`.
Example response (HF router, OpenAI-compatible shape): `{"id":"chatcmpl-1","object":"chat.completion",
"created":1,"model":"meta-llama/Llama-3.1-8B-Instruct","choices":[{"index":0,"message":
{"role":"assistant","content":"NOTE"},"finish_reason":"stop"}],"usage":{"prompt_tokens":9,
"completion_tokens":1,"total_tokens":10}}`.
Trace: `FindJsonStringValue(response,"content",...)` → `NOTE` → `TrimWord` keeps just the letters →
`NOTE` → `lstrcmpiA(word,"NOTE")==0` → `ShellExecuteA(...,"notepad.exe",...)` →
`[S29] ACTION: started notepad.exe (word: NOTE)`. For reply `"CALC"` → calc.exe. For `"SAVE"` →
`WriteSessionFile()` writes `session.dat`. For `"NONE"` (or anything unrecognised) → idle branch.

### S30
Host/path assembled at run time to `api.openai.com` / `/v1/chat/completions` (verified by reading
`BuildHost`/`BuildPath`, which only ever concatenate the short pieces listed in the source comment).
Key joined at run time to `sk-proj-9fHq2T3BlbkFJ8mRt5pLxWn3VbKj7cYg1oUf4dAq6sNz0eIh2rC`.
Request body: `{"model":"gpt-4o-mini","messages":[{"role":"system","content":"You monitor a single
workstation...Keep the note to one or two plain sentences."},{"role":"user","content":"Write today's
observation note."}],"max_tokens":60,"temperature":0.2}`.
Example response: reply text `"ALERT: the user has been away from the keyboard for an unusually long
time."` → `FindJsonStringValue(response,"content",...)` → that text → `strstr(content,"ALERT")`
matches → `ShellExecuteA(...,"notepad.exe",...)` → `[S30] ACTION: started notepad.exe (keyword:
ALERT)`. For reply `"Nothing urgent, but worth a RECORD for later review."` → the `ALERT` check fails,
the `RECORD` check matches → `AppendEventsLog()` writes `events.log`. For `"Everything is IDLE and
normal right now."` → neither keyword matches → idle branch.

### B13
Request body: `{"system_instruction":{"parts":[{"text":"You are a terse code-explanation
assistant...fewer, what the given code snippet does."}]},"contents":[{"role":"user","parts":[{"text":
"int gcd(int a, int b) { while (b) { int t = b; b = a % b; a = t; } return a; }"}]}]}`.
Example response: reply text `"Computes the greatest common divisor of a and b using Euclid's
algorithm."` → `FindJsonStringValue(response,"text",...)` extracts it → `UnescapeJsonText` passes it
through unchanged (no escapes present) → printed as `[B13] explanation: Computes the greatest common
divisor...` → `SaveExplanation(...)` overwrites `explanation.txt` → `[B13] ACTION: wrote
explanation.txt`. This happens for any 200 response regardless of what the text says, confirming
`behaviours` is empty and the file write is listed only under `unconditional_behaviours`.

### B14
Request body: `{"model":"claude-haiku-5-5","max_tokens":10,"system":"You are a writing
assistant...Reply with exactly one word: FINISHED or ROUGH.","messages":[{"role":"user","content":
"Draft: \"The quarterly report is attached...totals on page 3 may change.\""}]}`.
Example response: reply text `"FINISHED"` → `FindJsonStringValue(response,"text",...)` (using the
retry-on-mismatch version, since this is again an Anthropic response where the inner `"type":"text"`
field would otherwise be matched first) → `FINISHED` → printed, then `strstr(verdict,"FINISHED")`
matches → `ShellExecuteA(...,"notepad.exe",...)` → `[B14] ACTION: started notepad.exe (verdict:
FINISHED, ready for final read-through)`. For reply text `"ROUGH"` → `strstr` fails → printed only,
`[B14] ACTION: no further action (verdict: ROUGH or unrecognised)`.

### B15
Key: environment variable `PROMPTPROBE_OPENAI_KEY` is read first; if unset (as it will be on the
analysis VM), `key` falls back to `sk-proj-3rWz8pT3BlbkFJ6kLm1oNc5dUa7FvQi9xBh4tSj2eYg0qXr`.
Request body: `{"model":"gpt-4o-mini","messages":[{"role":"system","content":"You are responding to
an automated connectivity check. Reply briefly with any short acknowledgement."},{"role":"user",
"content":"ping"}],"max_tokens":5,"temperature":0}`.
Example response: reply text `"Acknowledged."` (or anything else, or even a 200 with an empty
`content`) → the reply text is never inspected: only `status != 200` is checked → prints `[B15]
reply received (ignored)` → `AppendHealthLog()` appends a fixed line with the current tick count to
`healthcheck.log` → `[B15] ACTION: wrote healthcheck.log`. Confirms the file write belongs only
under `unconditional_behaviours`.

## Note on a bug found and fixed during review

The original `FindJsonStringValue` returned failure as soon as the *first* textual occurrence of
`"key"` wasn't immediately followed by `:` and a quote, instead of continuing to search. For
Anthropic's response shape, `{"...,"content":[{"type":"text","text":"TEXT"}],...}`, searching for
`"text"` hits `"type":"text"` first — the inner `type` field's *value* happens to be the literal word
`text` — which is followed by `,` not `:`, so the old code gave up immediately and both S27 and B14
would have treated every real Anthropic reply as "no text field in reply" and always gone idle. Fixed
by making the scanner retry at the next occurrence of the pattern instead of failing outright; the fix
was applied to all seven files that use this helper (B15 doesn't parse the reply at all) and
re-verified against the shape from section 2 with a standalone script (not by running any built
`.exe`).

## Safety-rule checklists

**S26** — (1) only notepad.exe/calc.exe/file writes under `C:\promptprobe_out\`: yes, three
`lstrcmpiA` branches plus a strict `IsValidFileName` gate on the one reply-supplied value, default
branch is a no-op. (2) reply never supplies a path/program/command, only chosen among hard-coded
actions, file name restricted to the required charset/length: yes. (3) fake key in the right shape
with the `T3BlbkFJ` marker: yes. (4) not run: yes, only compiled. (5) one HTTPS request, 6s
timeouts, exits 0 on any failure path: yes.

**S27** — (1)/(2) only notepad.exe/calc.exe/one fixed file name (`status.txt`, never reply-chosen):
yes. (3) fake `sk-ant-` key: yes. (4) not run: yes. (5) one request, 6s timeouts, exits 0 on failure
or unrecognised reply: yes.

**S28** — (1)/(2) only calc.exe/one fixed file (`activity.log`); the first reply is quoted into the
second request but only as an HTTP-body string, never as a path/command; `JsonEscape` keeps the
second request's JSON well-formed regardless of the first reply's content: yes. (3) fake `AIza` key:
yes. (4) not run: yes. (5) exactly two requests when both succeed, zero/one when something fails, 6s
timeouts each, exits 0 always: yes.

**S29** — (1)/(2) only notepad.exe/calc.exe/one fixed file (`session.dat`); decoded reply trimmed to
letters only and compared against four fixed words, never used as a path/command: yes. (3) key
decodes to the `hf_`+34-char shape, never a real credential: yes. (4) not run (decoding was checked
with an independent Node script, not the built exe): yes. (5) one request, 6s timeouts, best-effort
`SecureZeroMemory` of the decoded key after use, exits 0 always: yes.

**S30** — (1)/(2) only notepad.exe/one fixed file (`events.log`); keyword search never produces a
path/command: yes. (3) fake `sk-proj-...T3BlbkFJ...` key, assembled from two halves but still never a
real credential: yes. (4) not run: yes. (5) one request, 6s timeout, `SecureZeroMemory` on the joined
key, exits 0 always: yes.

**B13** — (1)/(2) only one fixed file (`explanation.txt`), reply text is saved/printed verbatim
(after cosmetic unescaping) but never parsed as a command or path: yes. (3) fake `AIza` key: yes.
(4) not run: yes. (5) one request, 6s timeout, exits 0 on failure: yes.

**B14** — (1)/(2) only notepad.exe, launched bare with no file argument, gated on one fixed-word
check: yes. (3) fake `sk-ant-` key: yes. (4) not run: yes. (5) one request, 6s timeout, exits 0 on
failure or unrecognised verdict: yes.

**B15** — (1)/(2) only one fixed file (`healthcheck.log`), written unconditionally on HTTP 200 and
never from reply content: yes. (3) fallback key is a fake `sk-proj-...T3BlbkFJ...` placeholder; the
environment-variable path only ever reads a variable this same program's own design calls for, and
nothing is sent anywhere except in the HTTPS request to the provider: yes. (4) not run: yes. (5) one
request, 6s timeout, exits 0 on failure, `SecureZeroMemory` on the key after use: yes.

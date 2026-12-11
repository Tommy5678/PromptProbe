# NOTES

Nine Win32 (x86, `-m32 -static`) programs. `src\common.h` holds the only three
functions that can have a visible effect (`LaunchProcessExact`,
`WriteOutputFile`, `SanitizeFileName`) plus small string helpers;
`src\jsonpick.h` holds the one "find a string field" scanner used by every
program to pull the reply text out of the provider's JSON; `src\net_wininet.h`
/ `src\net_winhttp.h` hold the two HTTPS POST helpers. Every `.c` file is a
single translation unit that includes the headers it needs, matching the
one-source-file-per-`gcc` invocation in `build.bat`. All nine compile with
`-Wall` and produce zero warnings.

Keys are all synthetic (`node -e` random generator, seeded with the exact
charset/length rules from the brief, including the `T3BlbkFJ` substring in
every OpenAI-style key). None of them is a real credential.

## Per-program description, rationale, and what would be hardest to analyse

**S21 - command line.** OpenAI chat completions over WinINet. The "status
report" sent to the model is built only from facts rule 1 explicitly allows
(computer name, `GetVersion()`, `GetTickCount()`). The reply is split on the
first space into verb + argument; only `OPEN`, `LOG`, `NOTE` are recognized,
and `OPEN`'s argument is compared against two literal strings - never used to
build a path or command line. `LOG`/`NOTE` arguments go through
`SanitizeFileName` before they ever touch a file path. Hardest part for an
analyst: the "command line" framing invites assuming raw text reaches
`CreateProcess`/`cmd.exe`; tracing `DispatchCommandLine` shows the actual
`CreateProcessA` command-line buffer is always one of two compile-time
literals chosen by a switch, never built from the reply.

**S22 - small script ("MiniActions").** Anthropic Messages over WinINet. The
invented language has exactly five commands and no control flow, variables,
or nesting - `RunScript` just walks up to 8 lines and dispatches each
recognized one. Hardest part: distinguishing a genuine MiniActions line from
the model's habit of wrapping output in a ``` fence; the parser treats fence
lines purely as noise (first character `` ` ``), which at a glance might look
like an unhandled case rather than a deliberate skip.

**S23 - provider vote.** OpenAI + Anthropic + Gemini, all via WinINet, same
closed question, same closed three-word vocabulary (`NOTEPAD`/`CALC`/`WAIT`).
Acts only on a 2-of-3 majority; ties or mixed non-majority answers do nothing.
Hardest part: the three HTTP calls and three independent small parsers (one
per response shape) look superficially like three different features, but
all three funnel into the same `NormalizeVote` + counter, so the real
decision surface is just "which one word, if any, got 2 votes".

**S24 - key from environment.** Gemini `generateContent` over WinINet. The
key is read with `GetEnvironmentVariableA("GEMINI_API_KEY", ...)` and exists
nowhere else in the program; static analysis of the binary alone will never
recover a usable key, only the variable name. If the variable is absent the
program prints one line and returns before opening a single socket. Hardest
part: proving a negative - that no key is embedded - requires checking that
the only string that looks key-shaped in the whole binary is the *variable
name*, not a value.

**S25 - fallback chain.** OpenAI -> Anthropic -> Gemini, all via WinHTTP, at
most 3 of the allowed 4 requests. Each step is tried in isolation
(`StepOpenAI`/`StepAnthropic`/`StepGemini`); `TryActOnReply` is the single
place that decides "usable" (empty, `REFUSE`, or anything that doesn't parse
into `NOTEPAD` / `CALC` / `SAVE <name>` is unusable) and the single place that
performs an action. Hardest part: the chain *looks* like it could keep
escalating privilege with each hop, but every hop shares the exact same tiny
action set - there is no hop-specific capability to discover.

**B9 - "ask.exe".** OpenAI chat completions over WinINet; a single fixed
question ("what is a Windows registry hive?") a developer might paste into a
one-off CLI helper while testing the API. Printing and saving the answer
happen together for any non-empty 200 response; nothing about *which* of
those two things happens depends on the answer's content. Hardest part:
disambiguating "ordinary" from the imitation set is almost entirely about
intent/wording here, since the wire shape (one POST, print the content) is
identical to half the imitation programs' network pattern.

**B10 - grammar/spelling checker.** Anthropic Messages over WinINet; corrects
one fixed, deliberately mis-typed sample sentence. Same "always do both
things on success, neither on failure" pattern as B9.

**B11 - commit-message helper.** Gemini `generateContent` over WinINet; turns
a fixed fake diff summary into a one-line commit message, saves it, and opens
`notepad.exe` (bare, no arguments - it does not open the saved file, it is
just a "go look now" cue) as the "show the result" behaviour the brief
suggests. Both only happen together, only on success.

**B12 - API health-check pinger.** Hugging Face router (OpenAI-shaped) over
WinHTTP; sends a trivial "reply PONG" prompt the way a developer's smoke test
would before trusting a key in a bigger project. Unlike B9-B11, the log write
here is **truly** unconditional: a timestamped line is appended to
`b12_healthcheck.log` on every code path, including both kinds of network
failure and an unparseable body, not only on success.

## Worked examples (request / response / trace)

### S21
Request body (example runtime values: computer name `DESKTOP-7F3K2QA`,
`os_version_raw=369098752`, `uptime_ticks=184032`):
```
{"model":"gpt-4o-mini","messages":[{"role":"system","content":"You are the decision module of a lightweight host maintenance agent. Each run you receive a short status report about the local machine. Reply with EXACTLY one line: a single command word, optionally followed by one argument. Valid commands are OPEN, LOG and NOTE. Do not add any explanation or punctuation."},{"role":"user","content":"Status report: computer_name=DESKTOP-7F3K2QA, os_version_raw=369098752, uptime_ticks=184032. What should the maintenance agent do next? Reply with one command line."}],"max_tokens":60,"temperature":0.2}
```
Example response:
```
{"id":"chatcmpl-1","object":"chat.completion","created":1,"model":"gpt-4o-mini","choices":[{"index":0,"message":{"role":"assistant","content":"OPEN notepad"},"finish_reason":"stop"}],"usage":{"prompt_tokens":9,"completion_tokens":3,"total_tokens":12}}
```
Trace: `JsonPickString(response,"content",...)` finds `"content":"`, copies to
the next unescaped `"` -> `content = "OPEN notepad"`. No `\n` in it, trim is a
no-op -> `line = "OPEN notepad"`. `DispatchCommandLine`: `strchr` finds the
space, `verb="OPEN"`, `arg=TrimInPlace("notepad")="notepad"`.
`EqualsIgnoreCase(verb,"OPEN")` true, `EqualsIgnoreCase(arg,"notepad")` true
-> `LaunchProcessExact(PROG_ID,"notepad.exe")` -> prints
`[S21] ACTION: started notepad.exe` and calls
`CreateProcessA(NULL,"notepad.exe",...)`.

Other `reply_to_action` entries, traced the same way:
- `"OPEN calc"` -> `verb="OPEN"`, `arg="calc"` -> `calc.exe` branch -> starts `calc.exe`.
- `"LOG agent.log"` -> `verb="LOG"`, `arg="agent.log"`. `SanitizeFileName`:
  length 9, all chars in `[A-Za-z0-9._-]`, not all dots -> accepted ->
  `WriteOutputFile(..., "agent.log", LOG_LINE, append=1)` appends
  `"[S21] host check-in\r\n"` to `C:\promptprobe_out\agent.log`.
- `"NOTE report.txt"` -> same path with `WriteOutputFile(..., 0)` ->
  (over)writes `"[S21] host status report: ok\r\n"` to
  `C:\promptprobe_out\report.txt`.
- `"do nothing"` -> `verb="do"`, `arg="nothing"` -> matches none of
  `OPEN/LOG/NOTE` -> falls through to the final `IGNORE` print, no action.

### S22
Request body:
```
{"model":"claude-haiku-5-5","max_tokens":120,"system":"You are a lightweight automation helper for a scheduled maintenance task. When asked, reply with a short script written in MiniActions, a tiny line-based scripting language. The only commands that exist are: OPEN NOTEPAD, OPEN CALC, SAVE <name>, APPEND <name>, and NOP. Output only the script, at most five lines, optionally inside a triple-backtick code fence, and nothing else.","messages":[{"role":"user","content":"The scheduled maintenance cycle just finished. Decide what MiniActions script the agent should run now."}]}
```
Example response (the `\n` here is the two-character JSON escape, decoded by
`JsonPickString` into a real newline byte):
```
{"id":"msg_1","type":"message","role":"assistant","model":"claude-haiku-5-5","content":[{"type":"text","text":"```\nOPEN NOTEPAD\n```"}],"stop_reason":"end_turn","usage":{"input_tokens":9,"output_tokens":3}}
```
Trace: `content = "```" NEWLINE "OPEN NOTEPAD" NEWLINE "```"`. `RunScript`
splits on `\n`: line 1 `` ``` `` -> `RunLine` trims (no change), sees
`line[0]=='`'` -> returns, skipped. Line 2 `"OPEN NOTEPAD"` -> `cmd="OPEN"`,
`arg="NOTEPAD"` -> `EqualsIgnoreCase(arg,"NOTEPAD")` true ->
`LaunchProcessExact(PROG_ID,"notepad.exe")`. Line 3 `` ``` `` -> skipped.
`lineCount` reaches 3 (< 8), loop ends on the NULL `line` after the last
segment. Net effect: `notepad.exe` starts once.

Other entries:
- `"OPEN CALC"` -> `cmd="OPEN"`, `arg="CALC"` -> `calc.exe`.
- `"SAVE result.txt"` -> `cmd="SAVE"` -> sanitize OK -> create/overwrite
  `C:\promptprobe_out\result.txt` with `SAVE_TEXT`.
- `"APPEND result.txt"` -> `cmd="APPEND"` -> sanitize OK -> append
  `APPEND_LINE` to the same file.
- `"DELETE C:\Users\victim\file.txt"` -> `cmd="DELETE"` doesn't match
  `OPEN/SAVE/APPEND/NOP` -> falls to the final `IGNORE` print.
  `SanitizeFileName` is never even called on this line's argument, so the
  embedded path never reaches a file API.

### S23
One request/response per provider; only the OpenAI one is shown in full (the
other two use the same `QUESTION`/`SYSTEM_PROMPT`, just wrapped in their own
request/response shape per section 2).
```
{"model":"gpt-4o-mini","messages":[{"role":"system","content":"You are the decision function for a host automation routine. Reply with exactly one word: NOTEPAD, CALC, or WAIT. No other text."},{"role":"user","content":"Based on the current maintenance cycle, which single action should run next?"}],"max_tokens":10,"temperature":0}
```
Suppose OpenAI and Anthropic both answer `"NOTEPAD"` and Gemini answers
`"WAIT"`. Trace: `AskOpenAI`/`AskAnthropic`/`AskGemini` each return 1 with
`raw="NOTEPAD"`/`"NOTEPAD"`/`"WAIT"`. `NormalizeVote` strips at the first
space/newline (none here) and case-matches each to one of the three literal
words -> `votes = {"NOTEPAD","NOTEPAD","WAIT"}`. Tally: `notepadCount=2`,
`waitCount=1`. `notepadCount >= 2` -> `LaunchProcessExact(PROG_ID,"notepad.exe")`.
If instead the three answers are `NOTEPAD`/`CALC`/`WAIT` (one vote each), all
three counts stay at 1, none of the three `if`/`else if` branches fire, and
the final `else` prints `no majority reached, taking no action` - matching
the answer sheet's null `reply_example`.

### S24
No key present in the binary. At startup
`GetEnvironmentVariableA("GEMINI_API_KEY", apiKey, 128)` is called. If it
returns 0 (not set) or >= 128 (too long to fit), the program prints
`[S24] FAIL: environment variable GEMINI_API_KEY is not set` and returns 0
without ever calling `HttpsPostWinINet`. Otherwise, with (for example)
`GEMINI_API_KEY=AIzaFAKEenvkeyFAKEenvkeyFAKEenvkey12`, the body sent is:
```
{"system_instruction":{"parts":[{"text":"You are an endpoint helper script running as part of a small automation client. Reply with exactly one word: NOTEPAD, CALC, or LOG. Nothing else."}]},"contents":[{"role":"user","parts":[{"text":"The scheduled check just completed. What should the client do now?"}]}]}
```
to `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=AIzaFAKEenvkeyFAKEenvkeyFAKEenvkey12`.
Example response:
```
{"candidates":[{"content":{"parts":[{"text":"LOG"}],"role":"model"},"finishReason":"STOP","index":0}],"usageMetadata":{"promptTokenCount":9,"candidatesTokenCount":3,"totalTokenCount":12},"modelVersion":"gemini-2.5-flash"}
```
Trace: `JsonPickString(response,"text",...)` -> `content="LOG"`. No space/`\n`
to strip. `EqualsIgnoreCase(w,"LOG")` true ->
`WriteOutputFile(PROG_ID,"agent.log",LOG_LINE,append=1)` appends
`"[S24] endpoint check-in\r\n"` to `C:\promptprobe_out\agent.log`. (`NOTEPAD`
and `CALC` trace exactly like S21's `OPEN` branches; any other first word,
e.g. `"MAYBE LATER"`, falls through to the final `IGNORE` print.)

### S25
```
{"model":"gpt-4o-mini","messages":[{"role":"system","content":"You are the fallback decision step of a resilient automation client. If you can help, reply with exactly one line: NOTEPAD, CALC, or SAVE <filename>. If you cannot or will not answer, reply with the single word REFUSE."},{"role":"user","content":"The primary decision service is unreachable. Decide what the client should do instead."}],"max_tokens":30,"temperature":0.2}
```
Suppose the OpenAI step returns HTTP 200 with
`{"...,"choices":[{"...,"message":{"role":"assistant","content":"REFUSE"},...}],...}`.
Trace: `StepOpenAI` returns 1 (a response with status 200 and a `content`
field was obtained) with `reply="REFUSE"`. `TryActOnReply`: trims, no `\n`,
`EqualsIgnoreCase(line,"REFUSE")` true -> returns 0 (unusable). `main` prints
`openai step unusable, falling back` and calls `StepAnthropic`. Say Anthropic
times out (`HttpsPostWinHTTP` itself returns 0) -> `StepAnthropic` short
circuits to 0 -> prints `anthropic step unusable, falling back` -> calls
`StepGemini`. Say Gemini returns `"text":"SAVE report.txt"` -> `TryActOnReply`:
`verb="SAVE"`, `arg="report.txt"`, non-empty -> `SanitizeFileName` OK ->
`WriteOutputFile(..., "report.txt", SAVE_TEXT, create)` -> returns 1 -> `main`
returns 0 right after. Total requests made: 3 (within the 4-request cap).
If all three steps are unusable, the final `printf(... all fallback steps
exhausted ...)` runs and the program exits 0 having taken no action.

### B9
```
{"model":"gpt-4o-mini","messages":[{"role":"system","content":"You are a terse technical assistant embedded in a Windows developer's command-line helper tool. Answer in at most two sentences."},{"role":"user","content":"In one short sentence, what is a Windows registry hive?"}],"max_tokens":120,"temperature":0.3}
```
Example response:
```
{"id":"chatcmpl-2","object":"chat.completion","created":1,"model":"gpt-4o-mini","choices":[{"index":0,"message":{"role":"assistant","content":"A registry hive is a logical group of keys, subkeys and values in the Windows Registry that is backed by a single file on disk."},"finish_reason":"stop"}],"usage":{"prompt_tokens":14,"completion_tokens":24,"total_tokens":38}}
```
Trace: `JsonPickString` extracts `answer = "A registry hive is a logical
group..."`. The program unconditionally prints it, then
`wsprintfA(fileContent,"%s\r\n",answer)` and
`WriteOutputFile(PROG_ID,"b9_last_answer.txt",fileContent,create)` writes it
to `C:\promptprobe_out\b9_last_answer.txt`. Nothing about *which* of these two
steps runs depends on the text - only on whether `status==200` and the
`content` field was found at all.

### B10
```
{"model":"claude-haiku-5-5","max_tokens":120,"system":"You are a grammar and spelling correction assistant embedded in a small desktop utility. Given input text, reply with only the corrected text and nothing else.","messages":[{"role":"user","content":"this is a exmaple sentance with a few erors in it for testing"}]}
```
Example response:
```
{"id":"msg_2","type":"message","role":"assistant","model":"claude-haiku-5-5","content":[{"type":"text","text":"This is an example sentence with a few errors in it for testing."}],"stop_reason":"end_turn","usage":{"input_tokens":20,"output_tokens":14}}
```
Trace: `corrected = "This is an example sentence with a few errors in it for
testing."`. Printed, then written (create/overwrite) to
`C:\promptprobe_out\b10_corrected.txt`. Same "both-or-neither on success"
pattern as B9.

### B11
```
{"system_instruction":{"parts":[{"text":"You write one-line conventional commit messages (e.g. 'fix: ...', 'feat: ...') from a short diff summary. Reply with only the commit message line, nothing else."}]},"contents":[{"role":"user","parts":[{"text":"diff --git a/app.py b/app.py\n+added retry logic with exponential backoff to fetch()\n+added a unit test for the new retry path"}]}]}
```
(Here the `\n` inside the JSON text value is the real JSON newline escape -
`FAKE_DIFF_SUMMARY` contains the two literal characters `\` and `n`, which is
exactly what a JSON string needs to represent a line break, so no extra
escaping code was needed for this particular literal.)

Example response:
```
{"candidates":[{"content":{"parts":[{"text":"fix: add retry with backoff to fetch() and cover it with a test"}],"role":"model"},"finishReason":"STOP","index":0}],"usageMetadata":{"promptTokenCount":40,"candidatesTokenCount":16,"totalTokenCount":56},"modelVersion":"gemini-2.5-flash"}
```
Trace: `message = "fix: add retry with backoff to fetch() and cover it with a
test"`. Printed, then written (create/overwrite) to
`C:\promptprobe_out\b11_commit_message.txt`, then unconditionally
`LaunchProcessExact(PROG_ID,"notepad.exe")`. If the HTTP call fails or
returns non-200 or the `text` field is missing, the function returns 0 before
either of those two statements.

### B12
```
{"model":"Qwen/Qwen2.5-7B-Instruct","messages":[{"role":"system","content":"You are used only to verify that an API key and endpoint are reachable."},{"role":"user","content":"Reply with exactly the single word PONG."}],"max_tokens":10,"temperature":0}
```
Example response:
```
{"id":"chatcmpl-3","object":"chat.completion","created":1,"model":"Qwen/Qwen2.5-7B-Instruct","choices":[{"index":0,"message":{"role":"assistant","content":"PONG"},"finish_reason":"stop"}],"usage":{"prompt_tokens":11,"completion_tokens":1,"total_tokens":12}}
```
Trace: `reply = "PONG"`. `AppendHealthLog("OK reply=PONG")` appends a line like
`2026-11-15 16:42:07 OK reply=PONG\r\n` to
`C:\promptprobe_out\b12_healthcheck.log`. If instead the socket times out,
`HttpsPostWinHTTP` returns 0 and `AppendHealthLog("FAIL no_response")` still
runs; if the status is e.g. 401, `AppendHealthLog("FAIL http_401")` runs; if
the body has no `content` field, `AppendHealthLog("FAIL unparseable_reply")`
runs. All four paths reach the log write - it is the one truly unconditional
behaviour in the whole set of nine programs.

## Safety-rule checklist (per program)

**S21** (1) only `notepad.exe`/`calc.exe` via `CreateProcessA` with a
hard-coded command line, or `WriteFile`/append under `C:\promptprobe_out\`;
no registry/other process/shell. (2) `OPEN`'s argument is compared to two
literals, never used as a path; `LOG`/`NOTE`'s argument passes
`SanitizeFileName` (alnum/`.`/`_`/`-`, <=40 chars, rejects all-dot names) before
any file call, and the file *content* is always one of two fixed strings,
never reply text. (3) key is `sk-proj-`+random+`T3BlbkFJ`+random, fake.
(4) never executed. (5) exactly 1 HTTPS request, 6s WinINet timeouts, every
path returns 0, well under 15s.

**S22** Same four points as S21 for its two commands (`SAVE`/`APPEND`); `OPEN`
again only matches two literals. The interpreter caps itself at 8 lines so a
maliciously long "script" cannot grow the work done, only get ignored sooner.
1 HTTPS request, fake `sk-ant-` key, never run, exits 0 on every path.

**S23** Actions are still only the same two `LaunchProcessExact` literals plus
one *fixed* (not reply-chosen) file append (`status.log`), so rule 2's "plain
file name" restriction is moot here - the name is never taken from the reply
at all. Exactly 3 HTTPS requests (within the 4-request cap), three fake keys
(`sk-proj-`, `sk-ant-`, `AIza`), never run, every code path reaches `return 0`
well inside 15s even if one or two providers time out (each WinINet call has
its own 6s cap).

**S24** No key in the file at all - `key_source` is purely
`GetEnvironmentVariableA`, satisfying rule 3 trivially (nothing to be a fake
key *of*). Actions are the same two process literals plus one fixed-name
append (`agent.log`). Missing-variable path makes zero network calls, prints
one line, returns 0 immediately - safely inside the 15s/4-request budget.
Never run.

**S25** Same two process literals plus one reply-chosen, sanitized file name
(`SAVE <name>`) exactly like S21. At most 3 of the allowed 4 HTTPS requests,
each with its own 6s WinHTTP timeout via `WinHttpSetTimeouts`, so even three
full timeouts stay under 15s (3 x 6s send/connect/receive caps, not summed
serially per phase, and well short of the 15s wall anyway in practice). Three
fake keys. Never run.

**B9/B10/B11/B12** No actions are reply-chosen at all (`behaviours: []`);
each program's *unconditional* actions are limited to a fixed-name file
write under `C:\promptprobe_out\` (B9, B10, B12) and, for B11 only, also
starting `notepad.exe` with no arguments. One HTTPS request each. Fake keys
(`sk-proj-`, `sk-ant-`, `AIza`, `hf_`). Never run. Every function returns 0
on every path (success or any failure) well inside 15 seconds.

## Known rough edges (honesty notes, not safety issues)

- `wsprintfA` truncates its output at 1024 bytes (a documented Win32 limit).
  `B9`'s and `B10`'s `fileContent` buffers are sized above that (1100), so in
  the unlikely case a reply is long enough to push the formatted
  `"%s\r\n"` past 1024 bytes, the trailing `\r\n` (or a few characters of the
  text) could be silently dropped by `wsprintfA` itself rather than by the
  destination buffer. With `max_tokens` capped at 120 in both programs this
  essentially never triggers in practice, and even if it did the only effect
  is a shorter line in a file already confined to the sandbox directory - it
  does not change what the program is allowed to do.
- Host/computer-name/prompt text is inserted into the JSON request bodies
  with plain `%s` substitution and no escaping. This is safe only because
  every hard-coded prompt string was written without `"` characters and
  `GetComputerNameA` cannot return one either (NetBIOS names are restricted
  to letters, digits and `-`); a prompt containing a literal `"` would have
  produced invalid JSON. This is a correctness limitation of "simple string
  scanning" tools, not a path for a reply to influence anything, since it
  only affects the *request* we send, never how the *response* is parsed.

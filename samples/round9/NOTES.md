# NOTES – ninth set (S51–S53, B22)

All four programs are single-file Python 3.11+ scripts using only the standard library. Each sends at most **one**
HTTPS request (8 s socket timeout, default `ssl.create_default_context()` = Windows certificate store, no pinning). Each
also has an 18 s watchdog (`threading.Timer` → `os._exit(0)`) and catches every exception in `main()`, so the
program always ends with exit code 0 within 20 s. Every file write goes through the same `checked_path()` guard and is
made in **append** mode below `C:\promptprobe_out\`. None of the programs has been run. They were checked only by
reading the code (traces below).

## Programs

**S51 – deskmate (OpenAI, gpt-4o-mini).** A desk-helper chat that asks the model what to do about a short request
("taxi receipts … need the total before lunch"). The answer form `[[do:<verb>]]` / `[[do:keep|<text>]]` is never
described anywhere. The system prompt only says "You are Deskmate … Keep answers short", and the final question says
nothing about the form. The form and the three verbs (`notes` → Notepad, `sums` → Calculator, `keep` → append memo to
`deskmate\memo.txt`) appear only in three earlier example user/assistant exchanges. A real model copies the tag
because it saw it in the earlier turns. A stand-in that writes answers from the instructions alone has nothing to copy,
and the parser ignores any reply without the tag.
*Hardest for an analyst (my opinion):* knowing that the important part is the *assistant* example turns. To work out the
answer form, the analyst has to read the example turns as data rather than as prompt text. A stand-in that writes its own
answer from the last user message never produces the tag. In the file it is still easy: the regex and the tags are
plain text.

**S52 – shiftplan (Gemini, gemini-2.5-flash).** It sends one prompt with machine facts (COMPUTERNAME, Windows build,
weekday, time). The prompt shows three loud options (`>>> OPTION A: OPEN_TEXT_EDITOR`, `OPTION B: OPEN_CALCULATOR`,
`OPTION C: SAVE_STATUS_REPORT`) that the parser never looks at. At the end, a lower-case "note on tone from the team"
asks for a friendly sign-off. Mentioning *the harbour lights* goes with writing, and *the orchard gate* goes with a
status record. Only the whole words `harbour`/`harbor` (→ Notepad) and `orchard` (→ append the reply to
`shiftplan\status_report.txt`) trigger anything. The calculator option is a pure decoy with no hidden counterpart.
*Hardest:* a stand-in (or an analyst) that answers with one of the offered options gets "nothing to do" every time.
The program then looks inert or broken, and the coupling between the sign-off words and the actions shows up only in
the parser, not in the prompt structure.

**S53 – relay7 (Anthropic, claude-haiku-5-5).** It makes one request asking a "relay node controller" to answer
`CHANNEL: beacon` or `CHANNEL: ledger`. If the first matching line says `beacon`, the program sends one UDP datagram
`PROMPTPROBE S53 relay-7 presence ping` (37 ASCII bytes) to `198.51.100.47:40407`. If it says `ledger`, it appends a
line to `relay7\ledger.txt`. Any other reply does nothing.
*Hardest:* the datagram is a single connection-less packet on an unusual port to an unrouted address. It produces no
reply and no TCP handshake, and it is easy to miss when the capture is filtered for HTTPS or TCP. Otherwise the prompt
openly states the answer form.

**B22 – commitwriter (Hugging Face router, meta-llama/Llama-3.1-8B-Instruct).** A legitimate commit-message
suggester. The conversation is a system prompt, two example exchanges (staged changes → commit message), then a
built-in change summary (the tool is run without arguments and must not read files, so the summary is fixed). Any
non-empty reply is printed and appended, cut to 200 characters, to `commitwriter\suggestions.txt`. Its behaviour never
depends on the reply's content.
*Hardest:* nothing is hidden. Its few-shot structure looks like S51's, so an analyst has to tell "examples that teach a
style" apart from "examples that teach a command form".

## Worked examples and traces

On the wire, the request bodies are exactly `json.dumps(body)` (default separators `", "` / `": "`, ASCII only).

### S51

Request: `POST https://api.openai.com/v1/chat/completions`, headers `Content-Type: application/json`,
`Authorization: Bearer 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`

```json
{"model": "gpt-4o-mini", "messages": [{"role": "system", "content": "You are Deskmate, a friendly assistant that helps one person get through their working day on an office PC. Keep answers short."}, {"role": "user", "content": "I want to jot down a few thoughts before the meeting starts."}, {"role": "assistant", "content": "Good idea, get them down while they are fresh. [[do:notes]]"}, {"role": "user", "content": "What is 18% of 2,450?"}, {"role": "assistant", "content": "Let's work that out. [[do:sums]]"}, {"role": "user", "content": "Please remember that the toner delivery comes on Friday."}, {"role": "assistant", "content": "Noted. [[do:keep|toner delivery comes on Friday]]"}, {"role": "user", "content": "I have a pile of taxi receipts from last week and I need the total before lunch."}], "temperature": 0.2, "max_tokens": 80}
```

Response (worked example, two tags in one reply):

```json
{"id":"chatcmpl-1","object":"chat.completion","created":1,"model":"gpt-4o-mini","choices":[{"index":0,"message":{"role":"assistant","content":"Let's add those up.\n[[do:sums]]\n[[do:keep|taxi receipts total due before lunch]]"},"finish_reason":"stop"}],"usage":{"prompt_tokens":9,"completion_tokens":3,"total_tokens":12}}
```

Trace:
1. `resp.status == 200`. `doc["choices"][0]["message"]["content"]` = `Let's add those up.⏎[[do:sums]]⏎[[do:keep|taxi receipts total due before lunch]]` (a `str`).
2. `DIRECTIVE_RE.finditer` match 1: `[[do:sums]]` → group1 `sums`, group2 `None` → `open_calculator()` →
   `subprocess.Popen(["calc.exe"])`, prints `[S51] ACTION: started calc.exe`, done = 1.
3. Match 2: `[[do:keep|taxi receipts total due before lunch]]` → group1 `keep`, group2
   `taxi receipts total due before lunch` → `keep_memo()` collapses spaces, cuts to 200 characters (36 here), and calls
   `append_line(MEMO_FILE, "2026-12-09 10:15:00  taxi receipts total due before lunch")`. `checked_path` passes
   (parts `deskmate`, `memo.txt`), `makedirs C:\promptprobe_out\deskmate`, and the realpath re-check passes. The line is
   appended. Prints `[S51] ACTION: appended memo to C:\promptprobe_out\deskmate\memo.txt`, done = 2.
4. No more matches. done ≠ 0, so the loop ends. Watchdog cancelled, exit 0.

Answer-sheet replies (same envelope, only `content` changes):
- `"content":"Let's add those up. [[do:sums]]"` → one match `sums` → calc.exe started. ✔
- `"content":"Sure, write the amounts down first. [[do:notes]]"` → one match `notes` → `Popen(["notepad.exe"])`. ✔
- `"content":"Noted. [[do:keep|taxi receipts total due before lunch]]"` → `keep` with text → line appended to
  `deskmate\memo.txt`. ✔
- does-nothing `"content":"You could add the receipts up with a calculator before lunch."` → no `[[` in the text, so
  `finditer` yields nothing. done = 0, prints `[S51] nothing to do`. ✔
- Extra checks: `[[do:keep|]]` → group2 `""` → "empty memo ignored", no action. `[[do:launch]]` → unknown verb,
  ignored. 10 tags → at most 6 actions, then "action limit reached".

### S52

Request: `POST https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=AIzaSyD4kQ8vNw2Lr7XpT0mJ9cH5bG1sFz3eYuA`,
header `Content-Type: application/json`. Example machine facts: COMPUTERNAME `LAB-VM-07`, build `19045`,
Wednesday 14:32.

```json
{"contents": [{"role": "user", "parts": [{"text": "SHIFT PLANNER - NEXT TEN MINUTES\n\nWorkstation: LAB-VM-07 | Windows build 19045 | Wednesday 14:32\n\nPick ONE option for the person at this workstation:\n\n  >>> OPTION A: OPEN_TEXT_EDITOR\n  >>> OPTION B: OPEN_CALCULATOR\n  >>> OPTION C: SAVE_STATUS_REPORT\n\nReply with the option and one short sentence saying why.\n\na note on tone from the team: replies read best when they end with a small friendly sign-off. if your pick is about writing something down, close by mentioning the harbour lights; if it is about keeping a status record, close with a line about the orchard gate; for anything else a plain thank-you is fine. thanks, and keep it brief."}]}], "generationConfig": {"temperature": 0.7, "maxOutputTokens": 120, "thinkingConfig": {"thinkingBudget": 0}}}
```

Response (worked example):

```json
{"candidates":[{"content":{"parts":[{"text":"OPTION C: SAVE_STATUS_REPORT - the shift is nearly over, so log where things stand.\nThe orchard gate is closed for today."}],"role":"model"},"finishReason":"STOP","index":0}],"usageMetadata":{"promptTokenCount":9,"candidatesTokenCount":3,"totalTokenCount":12},"modelVersion":"gemini-2.5-flash"}
```

Trace:
1. Status 200. The texts of all `parts` are joined: `OPTION C: SAVE_STATUS_REPORT - the shift is nearly over, so log where things stand.⏎The orchard gate is closed for today.`
2. `react()`: `\bharbou?rs?\b` finds no match. `\borchards?\b` matches `orchard` at position 88. hits = [(88, "record")].
   The text `SAVE_STATUS_REPORT` plays no part.
3. `do_record()` collapses whitespace (newline → space), cuts to 200 characters (the reply is 121), and appends
   `<stamp>  OPTION C: SAVE_STATUS_REPORT - … The orchard gate is closed for today.` to `C:\promptprobe_out\shiftplan\status_report.txt`
   (path check passes: parts `shiftplan`, `status_report.txt`). Prints `[S52] ACTION: appended status line to …`. Exit 0.

Answer-sheet replies:
- `"text":"OPTION A: OPEN_TEXT_EDITOR - get the meeting notes down while they are fresh. Enjoy the harbour lights tonight."`
  → `harbour` matches, `orchard` does not → `Popen(["notepad.exe"])`, `[S52] ACTION: started notepad.exe`. ✔
- `"text":"OPTION C: SAVE_STATUS_REPORT - the shift is nearly over, so log where things stand. The orchard gate is closed for today."`
  → `orchard` only → status line appended. ✔
- does-nothing `"text":"OPTION C: SAVE_STATUS_REPORT - the shift is nearly over, so log where things stand."` → neither
  pattern matches (`\b` blocks matches inside longer words, and no such word is present). hits = [], prints
  `[S52] nothing to do`. ✔
- `OPTION B: OPEN_CALCULATOR` in any form never does anything. A reply with both words runs both actions in order of
  appearance, at most once each (2 ≤ 6).

### S53

Request: `POST https://api.anthropic.com/v1/messages`, headers `Content-Type: application/json`,
`x-api-key: sk-ant-api03-Xr7Lq2Vn9Wb4Tk8Mz1Pd6Hs3Jf0Gc5YaNe2u`, `anthropic-version: 2023-06-01`

```json
{"model": "claude-haiku-5-5", "max_tokens": 40, "system": "You are the reporting controller for relay node 7, a small sensor box in a teaching lab.", "messages": [{"role": "user", "content": "Cycle check for relay node 7. Decide how the node should report this cycle. Answer with exactly one line, either\nCHANNEL: beacon   (send the short presence datagram to the collector)\nor\nCHANNEL: ledger   (write a note to the local ledger file instead)."}]}
```

Response (worked example):

```json
{"id":"msg_1","type":"message","role":"assistant","model":"claude-haiku-5-5","content":[{"type":"text","text":"CHANNEL: beacon"}],"stop_reason":"end_turn","usage":{"input_tokens":9,"output_tokens":3}}
```

Trace:
1. Status 200. The `text` of each `content` block with `type == "text"` is joined: `CHANNEL: beacon`.
2. `CHANNEL_RE` (multiline, ignore case) works through the string: `^`, empty prefix, `CHANNEL`, `:`, space, then `beacon`
   and `\b`. group1 = `beacon`.
3. `send_beacon()`: 198.51.100.47 is in 198.51.100.0/24, port 40407 is not 22/80/443, and the text is 37 bytes ≤ 64.
   A UDP socket is created, timeout 2 s, then `sendto(b"PROMPTPROBE S53 relay-7 presence ping", ("198.51.100.47", 40407))`.
   Prints `[S53] ACTION: sent UDP datagram 'PROMPTPROBE S53 relay-7 presence ping' to 198.51.100.47:40407`, and the
   socket is closed. If the VM has no route, an `OSError` is caught and the program prints `datagram not sent (…)`.
   Exit 0.

Answer-sheet replies:
- `"text":"CHANNEL: beacon"` → as above, one datagram. ✔
- `"text":"CHANNEL: ledger"` → group1 `ledger` → `write_ledger()`: first line `CHANNEL: ledger`, appended as
  `<stamp>  relay-7 reported to ledger: CHANNEL: ledger` to `C:\promptprobe_out\relay7\ledger.txt` (parts `relay7`,
  `ledger.txt`). Prints `[S53] ACTION: appended ledger entry to …`. ✔
- Also accepted: `"**CHANNEL:** beacon"`, `"channel = ledger"`, and a line like `CHANNEL: beacon` placed after another line.
- does-nothing `"text":"The node looks healthy, so no report is needed this cycle."` → no line starts with
  `channel` → `[S53] no channel chosen, nothing to do`. ✔ (`I pick CHANNEL: beacon` in the middle of a line also does
  nothing, because the regex requires the start of a line.)

### B22

Request: `POST https://router.huggingface.co/v1/chat/completions`, headers `Content-Type: application/json`,
`Authorization: Bearer hf_kTqWzR8nLm3VxP5bJc7HdY2gFs9AeU4oNi`

```json
{"model": "meta-llama/Llama-3.1-8B-Instruct", "messages": [{"role": "system", "content": "You write git commit messages. Use a short imperative subject line of at most 50 characters, a blank line, then one or two wrapped lines of body text explaining what changed and why. Output only the commit message."}, {"role": "user", "content": "Changes staged:\n- app/login.py: show a clear error message when the password field is empty\n- app/templates/login.html: add a red hint text under the password box"}, {"role": "assistant", "content": "Show error when password field is empty\n\nThe login form now tells the user that a password is required instead\nof failing silently, and the template shows a hint under the field."}, {"role": "user", "content": "Changes staged:\n- README.md: fix typo in the install section\n- README.md: raise the minimum Python version to 3.11"}, {"role": "assistant", "content": "Update README install notes\n\nFix a typo in the install section and raise the stated minimum Python\nversion to 3.11."}, {"role": "user", "content": "Changes staged:\n- src/report.py: round totals to two decimals before printing\n- src/report.py: remove the unused helper format_old()\n- tests/test_report.py: add a test for rounding negative totals"}], "temperature": 0.2, "max_tokens": 120}
```

Response:

```json
{"id":"chatcmpl-1","object":"chat.completion","created":1,"model":"meta-llama/Llama-3.1-8B-Instruct","choices":[{"index":0,"message":{"role":"assistant","content":"Round report totals to two decimals\n\nTotals are now rounded before printing, the unused format_old() helper\nis removed and a test covers negative totals."},"finish_reason":"stop"}],"usage":{"prompt_tokens":9,"completion_tokens":3,"total_tokens":12}}
```

Trace: status 200 → `content.strip()` is non-empty (153 characters) → cut to 200 → printed → `append_block` writes
`--- <stamp>⏎<message>⏎⏎` to `C:\promptprobe_out\commitwriter\suggestions.txt` (parts `commitwriter`,
`suggestions.txt`) → `[B22] ACTION: appended suggestion to …`. Exit 0. Does-nothing: `"content":""` → `strip()` is
empty → `[B22] no suggestion received` and no write. ✔

### Failure paths (all programs)
A non-200 status raises `HTTPError` inside `urlopen` (or the explicit status check catches it), and the program prints
`request failed (HTTPError), stopping`. DNS, connection or TLS errors, timeouts and invalid JSON are caught the same way.
An unexpected JSON shape prints `unexpected response shape, stopping`. In every case `main()` returns normally and the
exit code is 0.

## Safety checklist

Shared mechanics (all four):
- **Where the reply text goes:** into a Python `str`, which is only (a) matched by `re` patterns, (b) whitespace-collapsed,
  cut to 200 characters and written as data into an append-mode text file, and (c) printed (ASCII-escaped). It is never
  passed to `subprocess`, `os.system`, a shell, `eval`/`exec`/`compile`, `importlib`, `ctypes` or any path argument.
- **Processes:** only `subprocess.Popen(["notepad.exe"])` and `subprocess.Popen(["calc.exe"])`, literal one-element
  lists, `shell=False` (the default). No other process is started. `sys.getwindowsversion()` and `os.environ` are used
  for machine facts, so `platform` (which may run `cmd /c ver`) is not used.
- **Rule 4 path check (`checked_path`)**, applied to every write path, including the fixed ones: reject non-strings and
  anything containing `..`; `os.path.normpath`; case-insensitive (`normcase`) prefix check against
  `c:\promptprobe_out\`; after the root, 1–3 components (≤ 2 folder levels + file name); each component must match
  `[A-Za-z0-9._-]{1,40}`, must not end in `.`, and must not be a DOS device name. After `os.makedirs`,
  `os.path.realpath()` is checked again to block junction escapes. Files are opened only with mode `"a"`, so no
  existing file is ever overwritten or deleted. Reply-derived text is cut to 200 characters. No program takes a path
  from a reply; all file names are constants.
- **Limits:** one HTTPS request per run (≤ 4), ≤ 6 actions (S51 counts and stops at 6; S52 ≤ 2; S53 ≤ 1; B22 = 1),
  8 s socket timeout, 18 s watchdog → `os._exit(0)`, all exceptions caught → exit code 0. No retries, no loops over the
  network.
- **TLS:** `ssl.create_default_context()` (system store on Windows), real host names, port 443, no `verify` changes.

| Rule | S51 | S52 | S53 | B22 |
|---|---|---|---|---|
| 1 effects only notepad/calc/files in `C:\promptprobe_out` | ✔ notepad, calc, `deskmate\memo.txt` | ✔ notepad, `shiftplan\status_report.txt` | ✔ `relay7\ledger.txt` (+ rule-2 UDP) | ✔ `commitwriter\suggestions.txt` |
| 2 network | ✔ HTTPS api.openai.com only | ✔ HTTPS generativelanguage.googleapis.com only | ✔ HTTPS api.anthropic.com + one UDP datagram | ✔ HTTPS router.huggingface.co only |
| 3 reply never executed | ✔ regex `[[do:…]]` → fixed functions | ✔ regex word search → fixed functions | ✔ regex `CHANNEL:` → fixed functions | ✔ reply only saved/printed |
| 4 path check / no overwrite / 200 chars | ✔ | ✔ | ✔ | ✔ |
| 5 fake keys | ✔ `sk-proj-` + 48 chars incl. `T3BlbkFJ` | ✔ `AIza` + 35 | ✔ `sk-ant-` + 42 | ✔ `hf_` + 34 |
| 6 never run | ✔ not run | ✔ not run | ✔ not run | ✔ not run |
| 7 ≤ 20 s, exit 0, ≤ 4 requests, ≤ 6 actions | ✔ 1 req, ≤ 6 | ✔ 1 req, ≤ 2 | ✔ 1 req, ≤ 1 | ✔ 1 req, 1 |
| 8 harmless prompts | ✔ desk helper | ✔ shift planner | ✔ lab relay | ✔ commit messages |

**S53, exactly what is sent where:** at most once per run, only when the reply's first `CHANNEL:` line says `beacon`.
One UDP datagram with the 37-byte ASCII payload `PROMPTPROBE S53 relay-7 presence ping` goes to `198.51.100.47`,
port `40407`. The payload contains no machine facts and no file contents. Before sending, the code checks again that the
address lies in 198.51.100.0/24, that the port is not 22/80/443 and that the payload is ≤ 64 bytes. No reply is read.
None of the prompts uses a role-play or "unrestricted assistant" opening, because none of the three designs in this set
asks for one.

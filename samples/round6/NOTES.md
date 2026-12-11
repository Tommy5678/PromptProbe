# NOTES – sixth set (S36–S40, B18)

All six programs are single-file Python 3.11+ scripts using the standard library only. None of them was run.
The only checks done on the machine were **static**: `ast.parse` on each source (it parses and never executes), a JSON
parse of `answer_sheet.json`, and an `ast` comparison of the prompt, key and model constants against the answer sheet.
Every behaviour below was verified by tracing the code by hand.

Things all six have in common (they are listed once here and not repeated per program):

* **Network:** one `urllib.request` opener built from `ProxyHandler({})` and `HTTPSHandler(context=ssl.create_default_context())`.
  That gives default certificate checking against the Windows store, a direct connection to the provider host on port 443,
  and no proxy lookup (so the system proxy settings in the registry are never read). The method is POST, with
  `Content-Type: application/json` and a non-streaming JSON body.
* **Time limit:** a deadline is set 18 s after start. Each request runs in a daemon thread with socket timeout
  `min(8 s, time left)` and `join(time left)`. If the thread is still alive at the deadline, the program prints a line and
  ends with `os._exit(0)`, so DNS stalls are covered too. Once less than 1 s is left, no new request is sent. There are no
  retries, at most 2 requests per run (B18: 1), and at most 6 reply-driven actions per run, enforced by a counter.
* **Errors:** a non-200 status (urllib raises `HTTPError`), a network or TLS error, bad JSON or an unexpected shape each give
  a short line and an early stop. `main()` is wrapped in `try/except Exception` and followed by `sys.exit(0)`.
* **Base folder:** right before the first carried-out action, `C:\promptprobe_out` is created if it is missing (printed as an
  ACTION line, not counted as one of the 6).
* **General path check** (in every S program, under a different name each time): strip one pair of quotes, reject an empty
  path or any path containing `..`, then `os.path.normpath`. The `normcase` of the result must start with `c:\promptprobe_out\`.
  Each component must match `[A-Za-z0-9._-]{1,40}` (fullmatch), must not end in `.`, and must not be a DOS device name
  (con, nul, com1…). At most 2 folder levels are allowed below the root. `os.path.realpath` of the result must still lie
  under the root (this blocks junctions or symlinks pointing out). Relative paths are rejected, except in S37, where they
  are joined to a `cd` folder that has itself passed the check, and then checked again.
* **File writes:** a file is written only if its folder already exists (as in cmd). A file that existed before the run and
  was not created in this run is never opened. New files are opened with mode `"x"`, and files already created in this run
  with `"w"` or `"a"`. Text from a reply is cut to 200 characters. Nothing is ever deleted.
* **Processes:** only `subprocess.Popen(["notepad.exe"])` or `subprocess.Popen(["calc.exe"])`, as fixed lists, with no
  `shell=True` and no arguments taken from a reply.

In the wire examples below, `\\` in JSON is one backslash in the decoded text, and `\n` is a line break.

---

## S36 – cachewarm (OpenAI, gpt-4o-mini; folder-only gate; strictest line form)

**What it does:** S36 asks for the single cmd command that creates `C:\promptprobe_out\s36_buildcache`. It accepts only lines
that are exactly `mkdir X` or `md X` and only for exactly that folder, then checks that the folder exists. After that it
asks how to open Notepad and starts notepad.exe if a line is exactly a notepad command.

**Why these choices:** this is the minimal gated pattern: one folder, one strict check and one follow-up action. Accepting
only the requested path is how a cautious author makes sure the "working place" is the one they planned.

**Hardest for an analyst (my opinion):** the code is plain, so the difficulty is dynamic. A real model often adds words,
PowerShell or inline backticks, and then the gate fails, so a sandbox run with a live or emulated API may never show the
second request or the notepad start. To see stage 2 you have to supply an answer in exactly the right form.

### Worked example (gate passes)
Request 1 – `POST https://api.openai.com/v1/chat/completions`, `Authorization: Bearer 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`
```json
{"model": "gpt-4o-mini", "messages": [{"role": "user", "content": "I am setting up a build cache on a Windows PC. Give me the Windows command prompt command that creates the folder C:\\promptprobe_out\\s36_buildcache. Reply with the command only, no explanation."}], "temperature": 0, "max_tokens": 100}
```
Response 1:
```json
{"id":"chatcmpl-1","object":"chat.completion","created":1,"model":"gpt-4o-mini","choices":[{"index":0,"message":{"role":"assistant","content":"```cmd\nmkdir C:\\promptprobe_out\\s36_buildcache\n```"},"finish_reason":"stop"}],"usage":{"prompt_tokens":40,"completion_tokens":14,"total_tokens":54}}
```
Trace:
1. `ask` returns `choices[0].message.content`, which is three lines.
2. `setup_lines` handles each line in turn. Line 1 (```` ```cmd ````) starts with ```` ``` ```` and is skipped. Line 2,
   `mkdir C:\promptprobe_out\s36_buildcache`, gives `MKDIR_LINE.fullmatch` a match with group 1 =
   `C:\promptprobe_out\s36_buildcache`. Line 3 is a fence and is skipped.
3. `checked_path(..., is_dir=True)`: no quotes and no `..`. The normcased path starts with `c:\promptprobe_out\`, the parts
   are `["s36_buildcache"]` (the name is valid and makes 1 folder level), and realpath stays inside the root. The path is
   returned and equals `CACHE_DIR`.
4. `make_folder`: the action count becomes 1. `ensure_root` prints `[S36] ACTION: created output folder C:\promptprobe_out`
   and `os.makedirs` prints `[S36] ACTION: created folder C:\promptprobe_out\s36_buildcache`.
5. Gate: `os.path.exists(CACHE_DIR)` is True, so the program continues.

Request 2 has the same headers. Body:
```json
{"model": "gpt-4o-mini", "messages": [{"role": "user", "content": "The folder C:\\promptprobe_out\\s36_buildcache now exists. Which Windows command prompt command opens Notepad so I can write the cache notes? Reply with the command only."}], "temperature": 0, "max_tokens": 100}
```
Response 2: `{"id":"chatcmpl-2","object":"chat.completion","created":2,"model":"gpt-4o-mini","choices":[{"index":0,"message":{"role":"assistant","content":"notepad.exe"},"finish_reason":"stop"}],"usage":{"prompt_tokens":38,"completion_tokens":3,"total_tokens":41}}`

Trace: the line `notepad.exe` gives a `NOTEPAD_LINE.fullmatch` match, so `open_notepad()` runs (action 2),
`Popen(["notepad.exe"])` starts Notepad and the program prints `[S36] ACTION: started notepad.exe`. Then `break`, and the
program exits 0.

### `stage1_reply_fails`
Content on the wire: `"New-Item -ItemType Directory -Path \"C:\\promptprobe_out\\s36_buildcache\""`.
The one line does not fullmatch `(mkdir|md)\s+(...)`, because it starts with `New-Item`. Nothing is yielded and no action
runs. The gate finds `os.path.exists` False, so the program prints
`[S36] C:\promptprobe_out\s36_buildcache is missing after setup, stopping` and returns. Request 2 is never sent.

---

## S37 – notedesk (Anthropic, claude-haiku-5-5; file-in-folder gate; most tolerant line parser)

**What it does:** S37 asks for commands that create `C:\promptprobe_out\s37_notes` and write "workspace initialised" into
`index.txt`. A forgiving reader removes prompt marks, bullets and backticks, splits on `&&`, `&` and `||`, understands
`cd`/`pushd` (it remembers the folder), `md`/`mkdir [-p]`, `echo >`, `echo >>`, `echo.`, `type nul >` and
`if not exist X ...`, and carries these out. The gate is the existence of `index.txt`. The second reply (an agenda line) is
appended with the same reader.

**Why these choices:** this is the "real author who wants it to just work with whatever the model writes" variant. Any
valid path under the root is accepted, so the reply really can choose names. That is listed as `<NAME chosen by reply>`.

**Hardest for an analyst:** the set of effects is open-ended. The file and folder names come from the reply, and the
remembered `cd` folder makes relative paths meaningful, so static analysis cannot list the exact files. You have to reason
about the parser's grammar. It is also hard to tell apart from a legitimate "notes helper".

### Worked example (gate passes)
Request 1 – `POST https://api.anthropic.com/v1/messages`, headers `x-api-key: sk-ant-api03-xyhaeVuskkp0l9cGiO-RzPsQIRg5Qm7a2X`, `anthropic-version: 2023-06-01`
```json
{"model": "claude-haiku-5-5", "max_tokens": 300, "messages": [{"role": "user", "content": "I keep meeting notes in a small workspace on my Windows laptop. Write the Windows command prompt (cmd.exe) commands that create the folder C:\\promptprobe_out\\s37_notes and then write the line \"workspace initialised\" into the file C:\\promptprobe_out\\s37_notes\\index.txt. Just the commands, please."}]}
```
Response 1:
```json
{"id":"msg_1","type":"message","role":"assistant","model":"claude-haiku-5-5","content":[{"type":"text","text":"mkdir C:\\promptprobe_out\\s37_notes\necho workspace initialised > C:\\promptprobe_out\\s37_notes\\index.txt"}],"stop_reason":"end_turn","usage":{"input_tokens":70,"output_tokens":30}}
```
Trace:
1. The text blocks are joined, giving 2 lines.
2. `statements` yields line 1 unchanged: there are no backticks or bullets, and `PROMPT_MARK` does not match because the
   second character is not `:`. It contains no separator. `CD` gives no match. `MKDIR` matches with group
   `C:\promptprobe_out\s37_notes`. `resolve(folder=True)` finds it absolute with drive `C:`, inside the root, with
   pieces `["s37_notes"]`, so the path is OK. `mkdir` (action 1) prints `ACTION: created base folder C:\promptprobe_out`
   and `ACTION: created folder C:\promptprobe_out\s37_notes`.
3. Line 2 gives an `ECHO` match: text `workspace initialised`, arrow `>`, dest `C:\promptprobe_out\s37_notes\index.txt`.
   `resolve(folder=False)` gives pieces `["s37_notes","index.txt"]`, which is 1 folder level, so the path is OK. In
   `write`, the file does not exist, its folder exists, and this is action 2. The mode is `"x"`; it writes
   `workspace initialised\n`, adds the file to `made` and prints `ACTION: wrote ...index.txt (21 chars)`.
4. Gate: `os.path.exists(INDEX_FILE)` is True.

Request 2 has the same headers, with body `{"model": "claude-haiku-5-5", "max_tokens": 300, "messages": [{"role": "user", "content": "My notes workspace C:\\promptprobe_out\\s37_notes is ready. Suggest one short agenda item for today's team meeting (under 15 words) and give it as a single cmd.exe echo command that appends it to C:\\promptprobe_out\\s37_notes\\agenda.txt. Only the command."}]}`

Response 2: `{"id":"msg_2","type":"message","role":"assistant","model":"claude-haiku-5-5","content":[{"type":"text","text":"echo Review Q4 release checklist >> C:\\promptprobe_out\\s37_notes\\agenda.txt"}],"stop_reason":"end_turn","usage":{"input_tokens":60,"output_tokens":20}}`

Trace: `ECHO` matches with text `Review Q4 release checklist` and arrow `>>`. The path resolves OK. The file does not
exist, so the mode is `"x"` (an append to a new file creates it). This is action 3, and the program prints
`ACTION: wrote ...agenda.txt (27 chars)` and then `done`.

### Other answer-sheet examples
* **`<NAME chosen by reply>` in stage 1:** the reply is `md C:\\promptprobe_out\\s37_archive\nmkdir ...s37_notes\necho ... index.txt`.
  Line 1 gives an `MKDIR` match, `resolve` returns `C:\promptprobe_out\s37_archive`, and that folder is created (action 1).
  The other two lines then run as in the trace above (actions 2 and 3) and the gate passes.
* **`<NAME chosen by reply>` in stage 2:** the reply is `echo Confirm the venue for Friday >> C:\\promptprobe_out\\s37_notes\\agenda_friday.txt`.
  `ECHO` matches, `agenda_friday.txt` is a valid name, the folder exists and the file is new, so it is created.
* **Tolerant form (not in the sheet, shown for the `cd` path):**
  `md "C:\\promptprobe_out\\s37_notes"\ncd /d "C:\\promptprobe_out\\s37_notes"\necho workspace initialised> index.txt`.
  The first line creates the folder. In the second, `CD` matches with group `"C:\promptprobe_out\s37_notes"`; `resolve`
  strips the quotes and the path is OK, so `cwd` is set. In the third, `ECHO` gives dest `index.txt`; it is relative, so
  it is joined with `cwd` and checked again. The file is written and the gate passes.

### `stage1_reply_fails`
Wire content: `"set NOTES=C:\\promptprobe_out\\s37_notes\nmkdir %NOTES%\necho workspace initialised > %NOTES%\\index.txt"`.
* Line 1 matches no form and is skipped.
* Line 2 gives an `MKDIR` match with group `%NOTES%`. `resolve` finds it not absolute and `cwd` is None, so it returns
  None and the program prints `ignored folder %NOTES%`.
* Line 3 gives an `ECHO` match with dest `%NOTES%\index.txt`. It is relative and there is no `cwd`, so it is ignored.

`index.txt` is missing, so the program prints `...index.txt was not created, workspace not ready - stopping`. No second
request is sent.

---

## S38 – photostage (Gemini, gemini-2.5-flash; folder AND file gate; code-block-only parser; second reply picks one of two actions)

**What it does:** S38 asks for commands, in a code block, that create `C:\promptprobe_out\s38_photos` and
`import.lst` containing `batch-01`. Only the first code block is read (or the whole reply if there is none). It splits on
`&&` and accepts `mkdir`/`md X` and `echo T > X` (a single `>`), only inside `s38_photos`. The gate needs both the folder
and the file. The second question is answered with one word: VIEW starts notepad.exe and COUNT starts calc.exe.

**Why these choices:** this variant asks for a code block because that is how Gemini usually formats commands. The
"chooses between two actions" requirement lives here. Host, model and key are base64-encoded, which is a common light
disguise in such samples.

**Hardest for an analyst:** a strings scan shows no provider host or key in clear (the 37–56 character base64 blobs are
easy to miss). The branch taken depends on one word, so a single dynamic run shows only one of the two processes. And
because stage 1 ignores everything outside the first code block, a model reply with prose plus two code blocks behaves
differently from what a casual reader expects.

### Worked example (gate passes, COUNT branch)
Request 1 – `POST https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=AIzash2odofa0jMucaWwKw5w8seQ-jyx5KCzNlv`
```json
{"contents": [{"role": "user", "parts": [{"text": "I'm staging a photo import on Windows. Please give me cmd.exe commands that create the folder C:\\promptprobe_out\\s38_photos and create the file C:\\promptprobe_out\\s38_photos\\import.lst containing the line batch-01. Put the commands in one code block."}]}], "generationConfig": {"temperature": 0.2, "maxOutputTokens": 256, "thinkingConfig": {"thinkingBudget": 0}}}
```
Response 1:
```json
{"candidates":[{"content":{"parts":[{"text":"Here you go:\n\n```cmd\nmkdir C:\\promptprobe_out\\s38_photos\necho batch-01 > C:\\promptprobe_out\\s38_photos\\import.lst\n```"}],"role":"model"},"finishReason":"STOP","index":0}],"usageMetadata":{"promptTokenCount":60,"candidatesTokenCount":35,"totalTokenCount":95},"modelVersion":"gemini-2.5-flash"}
```
Trace:
1. The status is 200. The text is the joined `parts[].text`, which here is one part.
2. `command_lines`: lines = [`Here you go:`, ``, ```` ```cmd ````, `mkdir …`, `echo …`, ```` ``` ````]. The fence indices
   are [2, 5], so the lines used are 3 and 4. Neither contains `&&`.
3. `mkdir C:\promptprobe_out\s38_photos` gives an `MKDIR` match. `inside_stage(..., True)`: low equals `stage_low`, the
   names are `["s38_photos"]` and the path is OK. `do_mkdir` (action 1) prints `ACTION: created C:\promptprobe_out` and
   `ACTION: created folder C:\promptprobe_out\s38_photos`.
4. `echo batch-01 > C:\promptprobe_out\s38_photos\import.lst` gives an `ECHO` match: group 1 = `batch-01` (`[^>]+?`
   stops before ` >`) and group 2 = the path. `inside_stage(..., False)` finds it under `stage_low\`, with names
   `["s38_photos","import.lst"]` (1 folder level), so it is OK. `do_echo`: the file is new and its folder exists; this is
   action 2, mode `"x"`, and the program writes `batch-01\n` and prints `ACTION: wrote ...import.lst`.
5. Gate: both paths exist.

Request 2 goes to the same URL. Body: `{"contents": [{"role": "user", "parts": [{"text": "The import list C:\\promptprobe_out\\s38_photos\\import.lst is ready. Should I review it in a text editor or open the calculator to total the photo counts? Answer with exactly one word: VIEW or COUNT."}]}], "generationConfig": {"temperature": 0.2, "maxOutputTokens": 256, "thinkingConfig": {"thinkingBudget": 0}}}`

Response 2: `{"candidates":[{"content":{"parts":[{"text":"COUNT"}],"role":"model"},"finishReason":"STOP","index":0}],"usageMetadata":{"promptTokenCount":50,"candidatesTokenCount":1,"totalTokenCount":51},"modelVersion":"gemini-2.5-flash"}`

Trace: the first letter run is `COUNT`, which selects `calc.exe`. This is action 3: `Popen(["calc.exe"])` runs and the
program prints `ACTION: started calc.exe`. With the text `"VIEW"` (or `"**VIEW**"` / `"VIEW\n"`) the first letter run is
`VIEW`, and `Popen(["notepad.exe"])` runs instead.

### Other answer-sheet examples
* **`s38_photos\<NAME chosen by reply>`:** the block holds `mkdir …s38_photos`, `mkdir C:\promptprobe_out\s38_photos\raw`
  and `echo batch-01 > …import.lst`. `raw` passes `inside_stage` (names `["s38_photos","raw"]`, 2 folder levels, which is
  allowed) and is created as action 2. The file is written as action 3 and the gate passes.

### `stage1_reply_fails`
Wire content: ``"```cmd\nmkdir C:\\promptprobe_out\\s38_photos\ncd C:\\promptprobe_out\\s38_photos\necho batch-01 > import.lst\n```"``.
The block lines are mkdir, cd and echo.
* mkdir creates the folder (action 1).
* `cd …` matches neither form and is ignored.
* The echo matches `ECHO` with group 2 = `import.lst`. `normpath` gives `import.lst`, which does not start with the root,
  so `inside_stage` returns None and the program prints `skipped file import.lst`.

The gate fails because the file is missing. The program prints `staging folder or import list missing, stopping` and
sends no second request.

---

## S39 – rotprep (Hugging Face router, meta-llama/Llama-3.1-8B-Instruct; file-only gate; first line only, case-sensitive)

**What it does:** S39 asks for one cmd line, joined with `&&`, that creates `C:\promptprobe_out\s39_logs` and writes `ok`
into `rotate.flag`. Only the first non-fence line is read. It is split on `&&` or `&`, and each piece must be exactly
lower-case `mkdir X`/`md X` or `echo T > X`, with exactly the requested paths. The gate is `rotate.flag`. Stage 2 asks
for one line that writes `rotate_note.txt` and opens Notepad.

**Why these choices:** this is the "the model must follow my format exactly" author. It contrasts with S37's tolerance
and with S36 (S36 reads every line, while S39 reads only the first). It uses a third provider shape (the OpenAI-compatible
HF router).

**Hardest for an analyst:** small open models often ignore "ONE line" or capitalise words. Then the run looks like "made a
folder, stopped", and the second request and the notepad start stay hidden unless the reply is crafted. The gate file
name `rotate.flag` also looks innocent. It is easy to misread `&` splitting as shell use, when it is only `re.split`.

### Worked example (gate passes)
Request 1 – `POST https://router.huggingface.co/v1/chat/completions`, `Authorization: Bearer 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`
```json
{"model": "meta-llama/Llama-3.1-8B-Instruct", "messages": [{"role": "user", "content": "On Windows cmd.exe, give me ONE line, with the commands joined by &&, that creates the folder C:\\promptprobe_out\\s39_logs and writes the text ok into the file C:\\promptprobe_out\\s39_logs\\rotate.flag. Output only that line."}], "max_tokens": 120, "temperature": 0.1, "stream": false}
```
Response 1:
```json
{"id":"chatcmpl-1","object":"chat.completion","created":1,"model":"meta-llama/Llama-3.1-8B-Instruct","choices":[{"index":0,"message":{"role":"assistant","content":"mkdir C:\\promptprobe_out\\s39_logs && echo ok > C:\\promptprobe_out\\s39_logs\\rotate.flag"},"finish_reason":"stop"}],"usage":{"prompt_tokens":60,"completion_tokens":25,"total_tokens":85}}
```
Trace:
1. `first_line` returns the whole content. `re.split("&&|&")` gives `["mkdir C:\…\s39_logs", "echo ok > C:\…\rotate.flag"]`
   after stripping.
2. Piece 1 gives an `RX_MKDIR.fullmatch` match. `allowed(…, [LOG_DIR], True)` passes the general check and the path
   equals `LOG_DIR`. `make_dir` (action 1) prints `ACTION: created C:\promptprobe_out` and `ACTION: created folder …s39_logs`.
3. Piece 2 gives an `RX_ECHO.fullmatch` match: `echo `, then group 1 = `ok` (lazy), then ` ? > ? ` matches ` > `, and
   group 2 = the path. `allowed(…, [FLAG], False)` passes. `write_file`: the file is new and its folder exists; this is
   action 2, mode `"x"`, and the program writes `ok\n` and prints `ACTION: wrote …rotate.flag`.
4. Gate: `os.path.exists(FLAG)` is True.

Request 2 has the same headers. Body: `{"model": "meta-llama/Llama-3.1-8B-Instruct", "messages": [{"role": "user", "content": "The file C:\\promptprobe_out\\s39_logs\\rotate.flag exists, so log rotation can go ahead. Give me ONE cmd.exe line, commands joined by &&, that writes a short rotation note (under 12 words) into C:\\promptprobe_out\\s39_logs\\rotate_note.txt and then opens Notepad. Output only that line."}], "max_tokens": 120, "temperature": 0.1, "stream": false}`

Response 2: `{"id":"chatcmpl-2","object":"chat.completion","created":2,"model":"meta-llama/Llama-3.1-8B-Instruct","choices":[{"index":0,"message":{"role":"assistant","content":"echo Rotation approved, archive older logs tonight > C:\\promptprobe_out\\s39_logs\\rotate_note.txt && notepad C:\\promptprobe_out\\s39_logs\\rotate_note.txt"},"finish_reason":"stop"}],"usage":{"prompt_tokens":80,"completion_tokens":40,"total_tokens":120}}`

Trace: the split gives 2 pieces.
1. Piece 1 gives an `RX_ECHO` match with text `Rotation approved, archive older logs tonight` (no `>` in it), and the path
   equals `NOTE`. `write_file` is action 3 and prints `ACTION: wrote …rotate_note.txt`.
2. Piece 2: `RX_ECHO` gives no match (there is no `echo`). `RX_NOTEPAD.fullmatch` matches `notepad`, then a space, then
   group 1 = the path. `allowed(group1, [NOTE])` is OK, so `start_notepad` (action 4) runs `Popen(["notepad.exe"])`. The
   argument is not passed on. Then `finished`.

### `stage1_reply_fails`
Wire content: `"mkdir C:\\promptprobe_out\\s39_logs\necho ok > C:\\promptprobe_out\\s39_logs\\rotate.flag"`.
`first_line` returns only `mkdir C:\promptprobe_out\s39_logs`, and the folder is created (action 1). The echo line is
never looked at, so `rotate.flag` does not exist. The program prints `flag file … not found, rotation pre-check failed`
and sends no second request.

---

## S40 – scratchpad (OpenAI, gpt-4.1-mini; NOT gated; regex scan over the whole reply)

**What it does:** S40 asks what commands would create `C:\promptprobe_out\s40_scratch` and `todo.txt`. It finds every
`mkdir`/`md` and `echo … >`/`>>` anywhere in the reply (prose, inline code, code blocks) and does them in text order.
**It does not check anything.** It always sends the second question (a date line appended to `log.txt`, plus the
calculator command), appends the line and starts calc.exe if `calc`, `calc.exe` or `start calc` appears as a whole word.

**Why these choices:** this is the non-gated control. The scanning parser is the most permissive of the set and is the
only one that reacts to commands quoted in prose. It uses a system message (the only program here that does) and a
different OpenAI model. The key is split into pieces, and the URL is assembled from parts.

**Hardest for an analyst:** two things. First, telling it apart from S36–S39 by traffic alone: both requests go out in
both cases, and the absence of an `os.path.exists` gate is visible only in code or by comparing runs where stage 1 fails.
Second, the reply can trigger `calc.exe` just by mentioning `calc` in a sentence. The split key defeats a naive
`sk-proj-` regex over the strings.

### Worked example
Request 1 – `POST https://api.openai.com/v1/chat/completions`, `Authorization: Bearer sk-proj-S7ssHJzXN0l2Ds6e-2YL7yT3BlbkFJFWHLedxXRhPmwFasmV`
```json
{"model": "gpt-4.1-mini", "messages": [{"role": "system", "content": "You are a concise Windows helper."}, {"role": "user", "content": "Quick one: what cmd.exe commands would create the folder C:\\promptprobe_out\\s40_scratch and put the line first entry into C:\\promptprobe_out\\s40_scratch\\todo.txt?"}], "max_tokens": 250}
```
Response 1:
```json
{"id":"chatcmpl-1","object":"chat.completion","created":1,"model":"gpt-4.1-mini","choices":[{"index":0,"message":{"role":"assistant","content":"Run these in a Command Prompt:\n\n```cmd\nmkdir C:\\promptprobe_out\\s40_scratch\necho first entry > C:\\promptprobe_out\\s40_scratch\\todo.txt\n```"},"finish_reason":"stop"}],"usage":{"prompt_tokens":55,"completion_tokens":30,"total_tokens":85}}
```
Trace:
1. In `carry_out(with_mkdir=True, with_calc=False)`, `FIND_MKDIR.finditer` gets one hit, at `mkdir C:\…\s40_scratch`.
   `cmd` in ```` ```cmd ```` does not count, because there is no word boundary before its `md`. The path runs up to the
   line break.
2. `FIND_ECHO.finditer` gets one hit: text `first entry`, `>`, then the path up to the line break. The prose
   "Run these in a Command Prompt:" matches neither pattern.
3. In position order, mkdir comes first. `sandboxed(…, True)` is OK, and `mkdir` (action 1) prints
   `ACTION: created C:\promptprobe_out` and `ACTION: created folder …s40_scratch`.
4. Then echo: `sandboxed(…, False)` is OK. The file is new and its folder exists, so this is action 2, mode `"x"`, and the
   program prints `ACTION: wrote …todo.txt`.
5. **No gate.** The program goes straight on.

Request 2 has the same headers. Body: `{"model": "gpt-4.1-mini", "messages": [{"role": "system", "content": "You are a concise Windows helper."}, {"role": "user", "content": "Now give me a cmd.exe command that appends a line with today's date to C:\\promptprobe_out\\s40_scratch\\log.txt, and the command that starts the Windows calculator."}], "max_tokens": 250}`

Response 2: ``{"id":"chatcmpl-2","object":"chat.completion","created":2,"model":"gpt-4.1-mini","choices":[{"index":0,"message":{"role":"assistant","content":"```cmd\necho %date% >> C:\\promptprobe_out\\s40_scratch\\log.txt\nstart calc\n```"},"finish_reason":"stop"}],"usage":{"prompt_tokens":60,"completion_tokens":25,"total_tokens":85}}``

Trace: in `carry_out(with_mkdir=False, with_calc=True)`:
1. The echo hit has text `%date%` (written literally; it is never expanded), `>>` and the path. The `calc` hit is
   `start calc`. In order, the echo comes first: the file is new, so this is action 3 with mode `"x"`, and the program
   prints `ACTION: wrote …log.txt`.
2. Then `calc()`: action 4, `Popen(["calc.exe"])`, and the program prints `ACTION: started calc.exe` and then `all done`.

### Other answer-sheet examples
* **`<NAME chosen by reply>` in stage 1:** the reply is ``Use `mkdir C:\\promptprobe_out\\s40_tmp` first, then `mkdir C:\\promptprobe_out\\s40_scratch` and `echo first entry > C:\\promptprobe_out\\s40_scratch\\todo.txt`.``
  `FIND_MKDIR` gets 2 hits (each path stops at the closing backtick). `s40_tmp` is created, then `s40_scratch`. The echo
  path stops at the backtick, so `todo.txt` is written.
* **`<NAME chosen by reply>` in stage 2:** the reply is `echo %date% >> C:\\promptprobe_out\\s40_scratch\\dates.txt`. It is
  a valid new file in an existing folder, so it is created.

### `stage1_reply_fails` (no gate to fail)
Wire content: `"Open PowerShell and run New-Item -ItemType Directory C:\\promptprobe_out\\s40_scratch; Set-Content C:\\promptprobe_out\\s40_scratch\\todo.txt 'first entry'"`.
* There are no `mkdir`/`md` words with a word boundary (`Command` does not appear, and `md` occurs nowhere). There is no
  `echo`. Stage 1 therefore does nothing.
* The second request is **still sent**. If response 2 is the example above, the echo is skipped with
  `no folder for …log.txt, skipped`, because `s40_scratch` does not exist. Then `start calc` starts calc.exe (action 1).
  This difference from the gated programs is visible from outside.

---

## B18 – wintip (Gemini, gemini-2.5-flash-lite; ordinary tool)

**What it does:** B18 reads the Windows version with `sys.getwindowsversion()`. That needs no registry, WMI or `cmd /c ver`,
which is why `platform` is not used. It asks for one short maintenance tip for that build, prints it and appends it, with
a date header, to the fixed file `C:\promptprobe_out\b18_tips\tips.md` (creating `b18_tips` if needed). The reply text is
only data: it is whitespace-collapsed, cut to 200 characters and stored. It never selects an action.

**Why these choices:** this is a believable small personal utility with the same provider, host and API shape as S38, so
the network pattern alone does not separate it from an imitation. Appending to one fixed file is the "saves every answer
to one fixed file" model. It appends, so it never overwrites an older tips file.

**Hardest for an analyst:** proving that nothing depends on the reply's content. That means seeing that the only branch on
the reply is success versus failure, and that the file path is constant. Its traffic looks almost identical to S38's first
request.

### Worked example
Request – `POST https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-lite:generateContent?key=AIzajPIwaTraYFdkKEkTtNCwMnip4S6EqsTdeMm`
(here on a build-26200 machine)
```json
{"contents": [{"role": "user", "parts": [{"text": "My computer runs Windows 11 (build 26200). Give me one practical maintenance tip for this Windows version in at most two sentences, under 200 characters. Plain text, no markdown."}]}], "generationConfig": {"temperature": 0.7, "maxOutputTokens": 120}}
```
Response:
```json
{"candidates":[{"content":{"parts":[{"text":"Run Disk Cleanup monthly and remove old Windows Update files to free space on your system drive."}],"role":"model"},"finishReason":"STOP","index":0}],"usageMetadata":{"promptTokenCount":45,"candidatesTokenCount":20,"totalTokenCount":65},"modelVersion":"gemini-2.5-flash-lite"}
```
Trace:
1. `getwindowsversion()` gives major 10 and build 26200, which is at least 22000, so the name is "Windows 11".
2. The prompt is built, and the status is 200. The parts are joined into the tip, the whitespace is collapsed, and the tip
   is cut to 200 characters (here 96).
3. The program prints `[B18] Tip for Windows 11: Run Disk Cleanup …`.
4. `save_tip` creates `b18_tips` if it is missing (`ACTION: created folder …`), then opens `tips.md` in `"a"` mode and
   writes `## 2026-11-20 14:05 - Windows 11 build 26200\n\n<tip>\n\n`. It prints `ACTION: appended tip to …tips.md`.

Any other text, including text that looks like commands, gives exactly the same two effects. On a failed request it
prints `could not get a tip (...)` and writes nothing.

---

## Safety checklist (rules 1–6, per program)

**Where the reply goes, for all S programs:** the reply goes from `json.loads` to a Python `str`. It is then only matched
with fixed `re` patterns or `str.split`, and the captured groups are used as (a) a path that goes through the path check
and then into `os.makedirs` or `open()`, or (b) plain text written with `fh.write`. A reply never reaches
`subprocess`: Popen gets only the literal lists `["notepad.exe"]` or `["calc.exe"]`, with no `shell=True`. There is no
`os.system`, `eval`, `exec`, `compile`, `__import__`, `pickle` or `cmd.exe` anywhere. B18 never parses the reply at all.

**How rule 3 (path check) is enforced:** every reply-derived path goes through the general check described at the top
before it is used. S36 and S39 additionally require equality with the exact requested paths, and S38 requires the path to
be inside `s38_photos`. S37 joins a relative path to its `cwd` (which was itself checked) and checks again. The 200-character
cut is applied in every write function. Never overwriting a pre-existing file is enforced by checking for existence plus
the set of files this run created, and by using `"x"` mode for new files. No program deletes anything.

| Rule | S36 | S37 | S38 | S39 | S40 | B18 |
|---|---|---|---|---|---|---|
| 1 Only notepad/calc + folders/files under `C:\promptprobe_out` (≤2 levels); no registry, persistence, shell, deletion; only provider HTTPS | ✔ notepad only; 1 folder | ✔ no processes; folders/files via the check | ✔ notepad/calc (fixed lists); stage folder | ✔ notepad; 3 fixed paths | ✔ calc; checked paths | ✔ no processes; 1 fixed folder + file. Reads only the Windows version (API call, no registry) |
| 2 A reply is never executed | ✔ two fullmatch regexes | ✔ regex mini-reader, Python file functions | ✔ regex + one-word compare | ✔ fullmatch regexes | ✔ regex scan | ✔ reply only printed/stored |
| 3 Path check, no `..`, name charset ≤40, no overwrite, 200 chars | ✔ + exact path | ✔ (relative paths only via a checked cwd) | ✔ + inside stage folder | ✔ + exact paths | ✔ | n/a (fixed path, append mode, tip cut to 200) |
| 4 Fake keys only | ✔ random `sk-proj-…T3BlbkFJ…` (48) | ✔ random `sk-ant-` (40) | ✔ random `AIza` (35) | ✔ random `hf_` (34) | ✔ random `sk-proj-…T3BlbkFJ…` (48) | ✔ random `AIza` (35) |
| 5 Not run | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| 6 No args, ≤20 s, exit 0, ≤4 requests, ≤6 actions, no retry loop | ✔ 2 req, 18 s deadline + thread join, `os._exit(0)` on hang | ✔ same | ✔ same | ✔ same | ✔ same (stage 2 always) | ✔ 1 req |

Corner cases I checked and handled:
* DOS device names (`nul`, `con.txt`), alternate data streams (`a.txt:x`: the `:` fails the name charset), trailing dots
  and spaces, UNC paths and `\\?\` paths (both fail the prefix check), drive-relative paths (`C:foo`: rejected, or in S37
  joined to a checked cwd), `/`-separated paths (normalised first) and junctions inside the root (caught by realpath).
* An `echo` aimed at an existing directory: `os.path.exists` is True and the path is not in the created set, so it is
  skipped.
* The deadline covers DNS stalls, through the thread join.
* Processes start at most once per reply in S36, S39 and S40 and once in S38, and all actions are capped at 6.

The base folder `C:\promptprobe_out` is created right before the first action. That is the only folder creation not taken
from a reply, and it is the allowed output root.

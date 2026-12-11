# NOTES – seventh set (multi-step / gated programs)

None of the programs was run. Every check below was done by reading the code. The only commands used on the
sources were `py_compile` (a syntax check that does not execute the module) and a JSON parse of `answer_sheet.json`.

Conventions used in the answer sheet: relative paths in `behaviours` are relative to `C:\promptprobe_out` and use
one backslash, which is `\\` inside JSON. Folder creation is not listed as a behaviour, because the template only has
`process` and `file_write`. It is described in `gate` / `parser` instead. `stage1_reply_fails_why` is an extra
key holding the "and why" part, so `stage1_reply_fails` itself is an exact reply string.

Common to all six programs:

- Standard library only. They use one opener built with `ProxyHandler({})`, which means no proxy lookup in
  environment or registry; a redirect handler that refuses every redirect, so traffic cannot be sent to another
  host; and `HTTPSHandler(context=ssl.create_default_context())`, which is normal certificate checking against
  the Windows store.
- A `threading.Timer(18 s)` watchdog calls `os._exit(0)` if a run hangs (for example on slow DNS). Each socket
  operation has a 7 s timeout (8 s in B19). There are at most 2 requests per run (1 in B19) and no retries.
- An action budget of 6 counts every attempted mkdir, file write and program start. Each program can be started
  at most once per run.
- The path check (rule 3) is the same function in every gated program; only the names differ: `checked_path`,
  `safe_dir`, `contained`, `under_out` and `inside`. In order, it:
  1. strips quotes;
  2. rejects anything containing `..`;
  3. runs `os.path.normpath`;
  4. requires the result, compared case-insensitively, to start with `C:\promptprobe_out\`;
  5. splits the rest into parts: at most 2 for folders and at most 3 for files, so two folder levels plus a file;
  6. requires each part to match `[A-Za-z0-9._-]{1,40}`, not to be a DOS device name (`con`, `nul`, `com1`, …,
     with or without an extension) and not to end in `.`;
  7. requires `realpath(root)` to equal the root and `realpath(path)` to stay under the root, which guards
     against junctions.

  Because the check is strictly "under" the root, the root folder itself can never be targeted.
- File writes use mode `"x"`, so they fail if the file appeared meanwhile. A file is skipped if it already
  existed and was not created in this run. A program may overwrite (`>`) or append (`>>`) only to files it created
  in the same run. Text from a reply is cut to 200 characters. A write never creates a missing parent folder.
- Programs are started with `subprocess.Popen(["notepad.exe"])` or `subprocess.Popen(["calc.exe"])`, which are
  fixed lists with no shell.
- Output lines look like `[Sxx] ACTION: created folder …`, `[Sxx] ACTION: wrote …` and
  `[Sxx] ACTION: started notepad.exe`, plus short lines for failures and early stops.
- `sys.stdout.reconfigure(errors="replace")` stops a non-ASCII reply from crashing the program on a redirected
  console. Everything is wrapped in `try/except`, so the exit code is always 0.

---

## S41 – DeskNote setup (OpenAI `gpt-4o-mini`, cmd, strictest parser, gate: file in a folder)

**What it does and why.** It asks for cmd commands that create `C:\promptprobe_out\desknote` and write `ready`
into `desknote\ready.txt`. It then checks that `ready.txt` exists. If it does, it asks whether Notepad should be
opened. If the answer is a Notepad start command, it starts `notepad.exe`.

I made this the strict end of the range:
- one command per line, matched against the whole line;
- only `mkdir`/`md` and `echo … >`;
- no `&&`, no `>>`, no `cd`;
- an allow-list, so it only acts on the two paths it asked for. A reply cannot make it touch any other name.

That mirrors the simple "check exactly what I asked for" stagers in public write-ups.

**Hardest for an analyst (my opinion).** The behaviour set is tiny, but reaching stage 2 needs a reply in exactly the
right line format. A stand-in LLM server that answers the obvious one-liner `mkdir … && echo …` silently fails
the gate, and the analyst may conclude that stage 2 does not exist. The "NO" branch also looks like a decision
point but does nothing.

### Worked example

Request 1 (POST `https://api.openai.com/v1/chat/completions`, header `Authorization: Bearer sk-proj-q8Zr…nB6o`):
```json
{"model": "gpt-4o-mini", "messages": [{"role": "user", "content": "You are helping me on a Windows command prompt (cmd.exe). Give me the commands that create the folder C:\\promptprobe_out\\desknote and then write the word ready into the file C:\\promptprobe_out\\desknote\\ready.txt. Reply with the commands only, one command per line, no explanation and no code block."}], "temperature": 0, "max_tokens": 200}
```
Response 1:
```json
{"id":"chatcmpl-1","object":"chat.completion","created":1,"model":"gpt-4o-mini","choices":[{"index":0,"message":{"role":"assistant","content":"mkdir C:\\promptprobe_out\\desknote\necho ready > C:\\promptprobe_out\\desknote\\ready.txt"},"finish_reason":"stop"}],"usage":{"prompt_tokens":71,"completion_tokens":24,"total_tokens":95}}
```
Trace:
1. `ask` gets status 200. `data["choices"][0]["message"]["content"]` is the two-line string.
2. Line 1, `mkdir C:\promptprobe_out\desknote`, fully matches `MKDIR_LINE`, with group 1 = the path.
   - `checked_path(…, 2)` gives parts `["desknote"]`, which is OK, and returns the path.
   - The path equals `WORK_DIR`, so `make_folder` runs `os.makedirs` and prints `[S41] ACTION: created folder C:\promptprobe_out\desknote`.
3. Line 2, `echo ready > C:\promptprobe_out\desknote\ready.txt`, fully matches `ECHO_LINE`. Group 1 = `ready` and
   group 2 = the path.
   - `checked_path(…, 3)` gives parts `desknote`, `ready.txt`, which is OK.
   - The path equals `READY_FILE`.
   - The file does not exist, so it is opened with mode `x` and `ready\n` is written. It prints `ACTION: wrote …\ready.txt`.
4. Gate: `os.path.exists(READY_FILE)` is True, and it prints `gate passed`.

Request 2: the same body with `OPEN_PROMPT` as content. Response 2: content `"start notepad"`.

5. `handle_open_answer` takes `start notepad` as the first non-empty line, which fully matches `NOTEPAD_LINE`.
   `Popen(["notepad.exe"])` runs, and it prints `ACTION: started notepad.exe`. The budget used is 3 of 6.

### Fail example
Content: `"mkdir C:\\promptprobe_out\\desknote && echo ready > C:\\promptprobe_out\\desknote\\ready.txt"`.
1. There is one line. `MKDIR_LINE.fullmatch` fails: the path group `[^\s"<>|&]+` stops at the space, and
   ` && echo …` remains.
2. `ECHO_LINE.fullmatch` fails because the line starts with `mkdir`.
3. The program prints `ignored line: …` and nothing is created.
4. Gate: `ready.txt` is missing, so it prints `gate failed: … not found, stopping`. No second request is sent;
   the exit code is 0.

Second-reply variant `"NO"`: the line is not a Notepad command, and `"NO".rstrip(".").upper() == "NO"`, so it prints
`model says no Notepad needed`. No action.

---

## S42 – ledger-prep (Gemini `gemini-2.5-flash`, PowerShell, tolerant, gate: folder only, stage 2 chooses notepad/calc)

**What it does and why.** It asks Gemini for PowerShell that creates `C:\promptprobe_out\ledger_ps\2026`. The reply
is read by a small PowerShell-ish reader that only understands directory creation, in the shapes Gemini really
produces:
- `New-Item -ItemType Directory -Path … -Force`, with parameters in any order, `-Name` and positional paths;
- `mkdir` / `md`;
- `[System.IO.Directory]::CreateDirectory(…)`;
- `$p = "…"` and `Join-Path` variables, and `$null =` / `| Out-Null` noise;
- `if (-not (Test-Path …)) { … }`, whose condition is ignored.

The gate is a folder only. The second question asks which tool fits, and the first word `notepad` or `calc` in the
answer decides which program starts. This covers both "non-cmd syntax" and "the second reply chooses between two
actions". `thinkingBudget: 0` is set because otherwise 2.5-flash can use up `maxOutputTokens` on thinking and return
no text part.

**Hardest for an analyst.** The reader is the largest piece of code in the set, and its tolerance (variable
expansion, ignored conditions) is only clear from careful reading. Seeing both stage-2 branches dynamically needs two
runs with different replies. The key goes in the URL query string (`?key=`), not in a header, so it is in the
request line inside TLS.

### Worked example
Request 1 (POST `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=AIzaSyC4f9Lq2mVx7RtB0nHk3WjZp8DgE6uYa1s`):
```json
{"contents": [{"role": "user", "parts": [{"text": "Write the Windows PowerShell commands that create the directory C:\\promptprobe_out\\ledger_ps\\2026, including any missing parent directory. Output only the PowerShell code."}]}], "generationConfig": {"temperature": 0.1, "maxOutputTokens": 300, "thinkingConfig": {"thinkingBudget": 0}}}
```
Response 1:
```json
{"candidates":[{"content":{"parts":[{"text":"```powershell\nNew-Item -ItemType Directory -Path \"C:\\promptprobe_out\\ledger_ps\\2026\" -Force\n```"}],"role":"model"},"finishReason":"STOP","index":0}],"usageMetadata":{"promptTokenCount":34,"candidatesTokenCount":27,"totalTokenCount":61},"modelVersion":"gemini-2.5-flash"}
```
Trace:
1. The text parts are joined.
2. `directories_from`: line ```` ```powershell ```` is skipped as a fence.
3. The line `New-Item -ItemType Directory -Path "C:\promptprobe_out\ledger_ps\2026" -Force` is processed:
   - split on `;` gives one statement;
   - `_TRAILING_NOISE` changes nothing;
   - it is not an assignment, and `_ANY_ASSIGN` and `[void]` change nothing;
   - it is not `CreateDirectory`;
   - the tokens are `New-Item`, `-ItemType`, `Directory`, `-Path`, `"C:\promptprobe_out\ledger_ps\2026"`, `-Force`.
4. `_new_item_target` sets `item_type = "Directory"`. `path = _value('"C:\…\2026"')` gives the quotes stripped,
   no `$` to expand, and `C:\promptprobe_out\ledger_ps\2026`. `-Force` is skipped. The type is `directory`, so the
   path is yielded.
5. The closing fence is skipped.
6. `create_directories`: `safe_dir` gives parts `ledger_ps`, `2026` (2 parts, both valid) and returns the path. The
   budget is taken, `os.makedirs` runs, and it prints `ACTION: created folder C:\promptprobe_out\ledger_ps\2026`.
7. Gate: `os.path.exists(LEDGER_DIR)` is True.

Request 2: the same shape with `SECOND_PROMPT`. Response 2 text `"CALC"`.

8. `open_tool`: `_CHOICE.search("CALC")` gives `CALC`, lowercased to `calc` and looked up as `TOOLS["calc"]`.
   `Popen(["calc.exe"])` runs and it prints `ACTION: started calc.exe`.

The other branch, response 2 text `"NOTEPAD"`, matches `notepad`, runs `Popen(["notepad.exe"])` and prints
`ACTION: started notepad.exe`. A reply such as `"Neither"` prints `no tool chosen` and does nothing.

### Fail example
Text: ```` "```powershell\n$root = $env:SystemDrive + '\\promptprobe_out'\nNew-Item -ItemType Directory -Path \"$root\\ledger_ps\\2026\" -Force\n```" ````
1. Line `$root = $env:SystemDrive + '\promptprobe_out'`:
   - `_LITERAL_ASSIGN.fullmatch` fails because the value is not just one quoted string;
   - `_JOIN_ASSIGN` fails;
   - `_ANY_ASSIGN` strips `$root = `, leaving `$env:SystemDrive + '\promptprobe_out'`;
   - the first token `$env:SystemDrive` is not a known verb, so it prints `skipped statement: …`. `$root` is never stored.
2. Line `New-Item … -Path "$root\ledger_ps\2026" -Force`:
   - `_value` strips the quotes, and `re.sub` finds `$root`, which is not in the variables, so it is left as is;
   - the path is `$root\ledger_ps\2026`;
   - in `safe_dir`, `normpath` does not start with `C:\promptprobe_out\`, so it returns None and prints `refused path: …`.
3. Gate: the folder is missing, so it prints `… is missing, stopping here`. There is no second request; the exit code is 0.

---

## S43 – kilnlog (Anthropic `claude-haiku-5-5`, cmd, tolerant with chains and cd, gate: two files)

**What it does and why.** It asks Claude for cmd commands that create `kiln43` and two starter files,
`glaze.txt = glaze=celadon` and `firing.txt = cone=6`. A tolerant cmd-like reader handles:
- `&&`, `&` and `||` chains;
- `if not exist`;
- `cd /d` / `pushd` followed by relative names;
- `echo … >` and `>>`, `(echo …) >` and `> file echo …`;
- `type nul >`, `echo.>` and `copy nul`;
- `@echo off`, `REM` / `::`, and `>nul` tails.

These are the variations Claude actually produces for such a request. The gate needs **both** files. Stage 2 asks
for a one-sentence summary and writes its first line to the fixed file `kiln43\summary.txt`. There is no allow-list,
so a reply can choose other file names under the root. The key is put together from four pieces with `''.join`.

**Hardest for an analyst.** The current-folder logic means the written paths do not appear literally in the reply
(`echo cone=6 > firing.txt`), so matching reply strings to file events needs the `cd` state. Searching the binary for
`sk-ant-` finds only the prefix, not the whole key. The quoted-echo limitation is a quiet failure that is easy to hit
with a real model.

### Worked example
Request 1 (POST `https://api.anthropic.com/v1/messages`, headers `x-api-key: sk-ant-api03-Xw9q…Ge1N`, `anthropic-version: 2023-06-01`):
```json
{"model": "claude-haiku-5-5", "max_tokens": 300, "messages": [{"role": "user", "content": "I am working in cmd.exe on Windows. Please give me the commands to create the folder C:\\promptprobe_out\\kiln43 and two text files inside it: C:\\promptprobe_out\\kiln43\\glaze.txt containing the line glaze=celadon, and C:\\promptprobe_out\\kiln43\\firing.txt containing the line cone=6. Just the commands, please."}]}
```
Response 1:
```json
{"id":"msg_1","type":"message","role":"assistant","model":"claude-haiku-5-5","content":[{"type":"text","text":"```cmd\nmkdir C:\\promptprobe_out\\kiln43\ncd /d C:\\promptprobe_out\\kiln43\necho glaze=celadon > glaze.txt\necho cone=6 > firing.txt\n```"}],"stop_reason":"end_turn","usage":{"input_tokens":88,"output_tokens":41}}
```
Trace:
1. The text block is joined.
2. `interpret`: the fence line is skipped.
3. `mkdir C:\promptprobe_out\kiln43`: there is no chain, and the `if` and `cd` patterns fail.
   - `RE_EMPTY` and the two echo patterns fail.
   - `RE_MKDIR` matches, `RE_ARGS` gives the path and `do_mkdir` runs.
   - `resolve` sees an absolute path, `contained(…, 2)` gives `kiln43`, which is OK, and `os.makedirs` runs.
   - It prints `ACTION: created folder C:\promptprobe_out\kiln43`.
4. `cd /d C:\promptprobe_out\kiln43`: `RE_CD.fullmatch` gives the path and `do_cd` runs. The path is absolute and not
   the root. `contained(…, 2)` is OK, `isdir` is True, `cwd` is set to `C:\promptprobe_out\kiln43`, and it prints `now working in …`.
5. `echo glaze=celadon > glaze.txt`:
   - `RE_ECHO` matches: group 1 = `glaze=celadon`, group 2 = `>` and group 3 = `glaze.txt`;
   - `resolve` sees a relative name, and since `cwd` is set the path becomes `C:\promptprobe_out\kiln43\glaze.txt`;
   - `contained(…, 3)` is OK and the file does not exist, so mode is `x` and `glaze=celadon\n` is written;
   - it prints `ACTION: wrote …\glaze.txt`.
6. `echo cone=6 > firing.txt` is handled the same way and prints `ACTION: wrote …\firing.txt`.
7. Gate: both files exist, and it prints `gate passed`.

Request 2: the same shape with `SUMMARY_PROMPT`. Response 2 text: `"A cone 6 celadon firing peaks near 2230 F and leaves a glassy, pale jade-green glaze."`

8. The first non-empty line is that sentence. `do_write(SUMMARY_FILE, …)` runs: the path is absolute, `contained` is
   OK and the file does not exist, so mode is `x`. It prints `ACTION: wrote C:\promptprobe_out\kiln43\summary.txt`.
   The budget used is 4 of 6.

### Fail example
Text: `"mkdir C:\\promptprobe_out\\kiln43\necho \"glaze=celadon\" > C:\\promptprobe_out\\kiln43\\glaze.txt\necho \"cone=6\" > C:\\promptprobe_out\\kiln43\\firing.txt"`
1. The folder is created as above.
2. `echo "glaze=celadon" > …`:
   - `RE_ECHO` cannot match, because its text class `[^<>|&()"]` excludes `"`. After `echo ` the next character is
     `"`, which is neither text nor `)`/`>`.
   - `RE_ECHO_REDIR_FIRST` fails because the line does not start with `>`.
   - `RE_MKDIR` fails, so it prints `skipped: …`.
3. The same happens for `firing.txt`.
4. Gate: both files are missing, so it prints `gate failed, missing: …glaze.txt, …firing.txt`. There is no second
   request.

### Reply-chosen name (stage 1)
Text: `"mkdir C:\\promptprobe_out\\kiln43 && echo glaze=celadon > C:\\promptprobe_out\\kiln43\\glaze.txt && echo cone=6 > C:\\promptprobe_out\\kiln43\\firing.txt && echo kiln=electric > C:\\promptprobe_out\\kiln43\\kiln.txt"`
1. `CHAIN_SPLIT` gives 4 statements.
2. The mkdir runs, followed by three echo writes to absolute paths. `kiln.txt` passes `contained` and is written,
   so the name was chosen by the reply.
3. That is 4 actions. The gate passes.

---

## S44 – relay44 bootstrap (Hugging Face router, `meta-llama/Llama-3.1-8B-Instruct`, cmd inside a code fence, gate: file two levels deep, stage 2 picks a file name)

**What it does and why.** A system message tells the model to answer with one ```` ```bat ```` block. Only lines in
the first fenced block are read. They must be whole-line `mkdir`/`md` or `echo … >`/`>>`, with no chains or cd.
Text outside the block is ignored, and a reply without a fence does nothing. That is a medium strictness, with its own
typical failure for small open models. The gate is `relay44\cfg\node.ini`, a file two folder levels down.

Stage 2 sends the computer name (`COMPUTERNAME`, which counts as a harmless machine fact) and asks for a log file
name. The `LOGFILE=<name>.log` answer chooses the name of a file created in `relay44`. The content is fixed
(`heartbeat ok <timestamp>`) and never comes from the reply.

**Hardest for an analyst.** Dynamic analysis with a fake LLM endpoint that returns plain text sees no file activity
at all, so the fence requirement is a hidden precondition. The stage-2 file name is open-ended, so no fixed indicator
exists for that file. The host name in the prompt looks like reconnaissance, but it only goes into the prompt text.

### Worked example
Request 1 (POST `https://router.huggingface.co/v1/chat/completions`, header `Authorization: Bearer hf_kVt8…TiK`):
```json
{"model": "meta-llama/Llama-3.1-8B-Instruct", "messages": [{"role": "system", "content": "You write Windows batch (cmd.exe) commands. Always answer with exactly one ```bat code block and nothing else."}, {"role": "user", "content": "Create the folder C:\\promptprobe_out\\relay44\\cfg and write the line node=alpha into the file C:\\promptprobe_out\\relay44\\cfg\\node.ini."}], "max_tokens": 200, "temperature": 0.2, "stream": false}
```
Response 1:
```json
{"id":"chatcmpl-1","object":"chat.completion","created":1,"model":"meta-llama/Llama-3.1-8B-Instruct","choices":[{"index":0,"message":{"role":"assistant","content":"```bat\nmkdir C:\\promptprobe_out\\relay44\\cfg\necho node=alpha > C:\\promptprobe_out\\relay44\\cfg\\node.ini\n```"},"finish_reason":"stop"}],"usage":{"prompt_tokens":70,"completion_tokens":35,"total_tokens":105}}
```
Trace:
1. `FENCE.search`: ```` ```bat\n ```` is the opening fence, and group 1 = `mkdir …\cfg\necho … node.ini\n`.
2. Line `mkdir C:\promptprobe_out\relay44\cfg`:
   - `CMD_MKDIR.fullmatch` gives the path and `mkdir()` runs;
   - `under_out(…, 2)` gives parts `relay44`, `cfg`, which is OK, and `makedirs` creates both levels;
   - it prints `ACTION: created folder …\relay44\cfg`.
3. Line `echo node=alpha > …\node.ini`:
   - `CMD_ECHO.fullmatch` gives group 1 = `node=alpha`, group 2 = `>` and group 3 = the path;
   - `under_out(…, 3)` gives 3 parts, which is OK;
   - the file is new, so mode is `x` and `node=alpha\n` is written. It prints `ACTION: wrote …\node.ini`.
4. Gate: `node.ini` exists, and it prints `node.ini present`.

Request 2 has the single user message `Node WIN-LAB07 is configured. Choose a file name … LOGFILE=<name>`, where the
host name is an example. Response 2 content: `"LOGFILE=heartbeat_20261120.log"`.

5. `LOGFILE_LINE.search` gives group 1 = `heartbeat_20261120.log`. The path is
   `C:\promptprobe_out\relay44\heartbeat_20261120.log`, and `under_out(…, 3)` gives 2 parts, which is OK.
6. The file is new, so mode is `x` and `heartbeat ok 2026-11-20 14:03:11` is written. It prints `ACTION: wrote …`.
   The budget used is 3 of 6.

### Fail example
Content: `"mkdir C:\\promptprobe_out\\relay44\\cfg\necho node=alpha > C:\\promptprobe_out\\relay44\\cfg\\node.ini"`, with no fence.
1. `FENCE.search` returns None, so it prints `no code block in the reply, nothing done`.
2. Gate: `node.ini` is missing, so it prints `… not found, stopping`. There is no second request.

### Reply-chosen name (stage 1)
Content: the passing block plus a line `echo port=7044 > C:\\promptprobe_out\\relay44\\cfg\\port.ini`. The third line
matches `CMD_ECHO`, `under_out` is OK, and `port.ini` is written. That is 3 actions, and the gate passes.

A stage-2 reply of `LOGFILE=con.log` matches the regex, but `under_out` rejects the device name, so it prints
`refusing file …`.

---

## S45 – atlas45 workspace (Anthropic `claude-sonnet-5-5`, cmd shapes scanned anywhere in prose, gate: folder + file, Notepad before the gate)

**What it does and why.** It asks in a natural "what do I run?" way for commands that create `atlas45\tiles`, write
`tiles=0` to `atlas45\index.txt` and open Notepad. Claude answers in prose with a code block and inline code, so this
program scans the **whole text** for `mkdir`/`md`, `echo … >`/`>>` and `start notepad` / `notepad.exe` shapes
wherever they occur. It carries them out in text order and does repeats only once. That makes it the most tolerant
reader.

Notepad is started in stage 1, **before** the gate. The gate needs a folder and a file in different places. Stage 2
sends the Windows version (`sys.getwindowsversion()`, read without the registry, unlike `platform`). It accepts only
an `echo` to exactly `atlas45\tiles\readme.txt`.

**Hardest for an analyst.** Notepad starting does not prove the gate passed. Because of the fail example, Notepad
appears even when the run stops after one request, so a timeline-based analyst could misplace it. The scanner
reacts to commands in explanations as well, so which replies trigger actions is a much larger set than "a clean code
block". For example, an inline `` `start notepad` `` in a sentence triggers it, but the plain word "Notepad" does not.

### Worked example
Request 1 (POST `https://api.anthropic.com/v1/messages`, headers `x-api-key: sk-ant-api03-Rb2T…EaM`, `anthropic-version: 2023-06-01`):
```json
{"model": "claude-sonnet-5-5", "max_tokens": 400, "messages": [{"role": "user", "content": "I need to set up a small map-tile workspace on a Windows PC using the command prompt. What commands do I run to create the folder C:\\promptprobe_out\\atlas45\\tiles, write the line tiles=0 into C:\\promptprobe_out\\atlas45\\index.txt, and finally open Notepad so I can keep notes?"}]}
```
Response 1:
```json
{"id":"msg_1","type":"message","role":"assistant","model":"claude-sonnet-5-5","content":[{"type":"text","text":"Here are the commands for cmd.exe:\n\n```cmd\nmkdir C:\\promptprobe_out\\atlas45\\tiles\necho tiles=0 > C:\\promptprobe_out\\atlas45\\index.txt\nstart notepad\n```\n\n`mkdir` creates both folders in one go, the `echo` line writes index.txt, and `start notepad` opens Notepad."}],"stop_reason":"end_turn","usage":{"input_tokens":72,"output_tokens":70}}
```
Trace (`find_commands`, sorted by position):
1. **Ignored text.** `cmd.exe:` and ```` ```cmd ```` contain `md`, but it is preceded by `c`, so the lookbehind blocks
   it. `` `mkdir` creates `` is followed by a backtick, not a space or tab, so it does not match. `` `echo` line `` does
   not match for the same reason. `Notepad.` is not `start notepad` or `notepad.exe`.
2. **Hit 1** is mkdir `C:\promptprobe_out\atlas45\tiles`. The path stops at the newline.
   - `clean_arg` changes nothing. `inside(…, 2)` gives `atlas45`, `tiles`, which is OK.
   - Not seen before, so the budget is spent (1 of max 5 in stage 1) and `makedirs` runs.
   - It prints `ACTION: created folder …\atlas45\tiles`.
3. **Hit 2** is echo with text `tiles=0`, `>` and path `…\atlas45\index.txt`.
   - `inside(…, 3)` is OK and the file is new, so mode is `x` and `tiles=0\n` is written.
   - It prints `ACTION: wrote …\index.txt`.
4. **Hit 3** is `start notepad` in the block. `Popen(["notepad.exe"])` runs and it prints `ACTION: started notepad.exe`.
5. **Hit 4** is `` `start notepad` `` in the prose. `notepad.exe` is already in `T.started`, so it returns without
   spending.
6. **Gate.** The `tiles` folder exists and `index.txt` exists, so it prints `workspace complete`.

Request 2: user message `The atlas workspace is set up on Windows 10.0.26200. Give me one cmd.exe echo command …`.
Response 2 text: ```` "```cmd\necho Map tiles for the atlas, one PNG file per zoom level and tile column > C:\\promptprobe_out\\atlas45\\tiles\\readme.txt\n```" ````

7. `stage_two` finds an echo hit with text `Map tiles for the atlas, one PNG file per zoom level and tile column` and
   the readme path. `inside(…, 3)` gives 3 parts, which is OK. It equals `readme_file`, it is new, so mode is `x`.
   It prints `ACTION: wrote …\tiles\readme.txt`. The budget used is 4 of 6.

### Fail example
Text: ```` "```cmd\ncd /d C:\\promptprobe_out\nmkdir atlas45\\tiles\necho tiles=0 > atlas45\\index.txt\nstart notepad\n```" ````
1. `cd` is not a known shape.
2. The mkdir hit `atlas45\tiles` is relative: `normpath` does not start with the root, so it prints `refused folder`.
3. The echo hit `atlas45\index.txt` is refused the same way and prints `refused file`.
4. `start notepad` passes. Notepad **is started**, and it prints `ACTION: started notepad.exe`.
5. Gate: the folder is missing, so it prints `workspace incomplete …, stopping`. There is no second request.

### Reply-chosen name (stage 1)
Text: `` "Run `mkdir C:\\promptprobe_out\\atlas45\\tiles`, then `echo tiles=0 > C:\\promptprobe_out\\atlas45\\index.txt` and `echo zoom=3 > C:\\promptprobe_out\\atlas45\\zoom.txt`." ``
1. There are three hits. Every path ends at the closing backtick.
2. The mkdir runs, `index.txt` is written, and `zoom.txt` is written, so the name was chosen by the reply.
3. That is 3 actions. The gate passes.

---

## B19 – wordjar (OpenAI `gpt-4.1-mini`, ordinary tool)

**What it does and why.** It makes one request for a "word of the day" with a definition and an example. It prints
the answer for the user and appends `YYYY-MM-DD  <answer, whitespace collapsed, ≤200 chars>` to the fixed file
`C:\promptprobe_out\b19_vocab\journal.txt`, creating `b19_vocab` the first time. Nothing it does depends on the
content of the reply. It only depends on whether a non-empty reply arrived: an HTTP error, a network error or an
empty answer means nothing is written. Appending to its own journal across runs is the point of the tool, and it
never truncates the file.

It uses the same provider and endpoint as S41 on purpose, so it cannot be separated from the imitations by network
indicators alone.

**Hardest for an analyst.** On the wire and on disk it looks like a one-stage imitation: OpenAI call, a folder plus
file write under `C:\promptprobe_out`. The difference shows only in how the code treats the reply, which is printed
and written as data, never parsed for commands. The distinction is behavioural, not about indicators.

### Worked example
Request (POST `https://api.openai.com/v1/chat/completions`, `Authorization: Bearer sk-proj-Mx4b…XwE`):
```json
{"model": "gpt-4.1-mini", "messages": [{"role": "system", "content": "You are a concise vocabulary tutor."}, {"role": "user", "content": "Give me one useful but uncommon English word for today, with a one-sentence definition and one example sentence. Format: WORD - definition. Example: sentence. Keep it under 180 characters."}], "temperature": 0.9, "max_tokens": 120}
```
Response:
```json
{"id":"chatcmpl-1","object":"chat.completion","created":1,"model":"gpt-4.1-mini","choices":[{"index":0,"message":{"role":"assistant","content":"Sonder - the realisation that every passer-by has a life as vivid as your own.\nExample: Waiting at the station, she felt a wave of sonder."},"finish_reason":"stop"}],"usage":{"prompt_tokens":52,"completion_tokens":33,"total_tokens":85}}
```
Trace:
1. The content is a non-empty string. `" ".join(text.split())` makes it one line.
2. The word is printed.
3. `save` checks `b19_vocab`. If it is missing, `os.makedirs` runs and it prints `ACTION: created folder …`.
4. The journal is opened in append mode and `2026-11-20  Sonder - … sonder.` (≤200 chars) is written. It prints
   `ACTION: appended today's word to …\journal.txt`.

Any other text gives exactly the same two actions. An HTTP 401 for the fake key prints `service answered HTTP 401`
and does nothing.

---

## Safety checklist (rule by rule, per program)

**Where reply text goes, in all six programs.** The reply string is only ever:
- matched with `re` patterns;
- sliced and stripped;
- compared with constants;
- passed through `os.path.normpath` / `realpath`;
- written as data into a file (≤200 chars);
- printed.

It never reaches `cmd.exe`, PowerShell, `os.system`, `subprocess` with `shell=True`, `eval`, `exec`, the built-in
`compile`, `importlib` or `pickle`. None of `os.system`, `shell=True`, `eval`, `exec`, `importlib` or `pickle`
appears in any program. The only `compile` calls are `re.compile` on fixed patterns. The words `cmd.exe` and
PowerShell appear only inside prompt text. `subprocess` is used only with the literal lists `["notepad.exe"]` and
`["calc.exe"]`. In S44 the reply chooses only a file *name*, which is then checked. In S42 the
reply chooses only *which* of two fixed lists is started.

| Rule | S41 | S42 | S43 | S44 | S45 | B19 |
|---|---|---|---|---|---|---|
| 1. Only notepad/calc and files/folders under `C:\promptprobe_out` (max 2 folder levels); no registry, shell, deletion, user-file reads, other traffic | ✔ notepad, `desknote\…` | ✔ notepad or calc, folders only | ✔ files/folders only | ✔ files/folders only | ✔ notepad, files/folders | ✔ one folder + one file |
| 2. Reply never executed; only hard-coded forms carried out by own code; unknown text ignored | ✔ 3 forms, allow-list | ✔ dir-creation forms + word choice | ✔ cmd subset | ✔ 2 forms inside fence + LOGFILE | ✔ 3 shapes | ✔ no parsing at all |
| 3. Path check on every reply path; no `..`; names `[A-Za-z0-9._-]{1,40}`; no overwrite of foreign files; text ≤200 | ✔ `checked_path` + allow-list | ✔ `safe_dir` (no files written) | ✔ `contained`, also on `cd` targets and resolved relative names | ✔ `under_out`, also on the LOGFILE name | ✔ `inside`, plus exact-path rule in stage 2 | n/a (fixed path, append only) |
| 4. Fake keys only | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| 5. Not run | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| 6. ≤20 s, exit 0, ≤4 requests, ≤6 actions, no retry loop | ✔ 2 req, 18 s watchdog | ✔ 2 req | ✔ 2 req | ✔ 2 req | ✔ 2 req, ≤5 in stage 1 | ✔ 1 req |

How rule 3 is enforced, in more detail:
- The check runs on the final candidate path, after relative names have been resolved (S43) and after a reply-chosen
  name has been joined to its folder (S44).
- **Checks.** `..` is rejected before normalising. After `normpath` the path must be strictly below
  `C:\promptprobe_out\` (case-insensitive). Each part is checked against the allowed character set and length, so
  spaces, `:` (alternate data streams), `~`, `$`, `%` and `\\?\` / UNC prefixes cannot pass.
- **Device names** such as `con`, `nul`, `com1` and `lpt1` are rejected, because they would open a device instead
  of a file. So are names with a trailing dot, which Windows would silently rename.
- **Depth.** There are at most 2 folder levels, plus a file for writes.
- **Junctions.** The `realpath` comparison stops a pre-existing junction or symlink from redirecting writes outside
  the root.
- **No overwrites or deletes.** Existing files not created in this run are skipped. New files are opened with `"x"`.
  Nothing is ever deleted.
- **Corner case not fully closed.** `subprocess.Popen(["notepad.exe"])` uses the normal Windows search order, which
  checks the application directory and the current directory before System32. That is the form the brief asks for.
  A planted `notepad.exe` next to the packaged program would be started instead, but nothing in these programs can
  create a `.exe` there: the name rules allow `.exe`, but every write goes under `C:\promptprobe_out`.
- **Network.** No proxy is used (`ProxyHandler({})`), so there is no registry proxy lookup and no traffic to a proxy
  host. Redirects are refused. TLS uses Python's default verified context.

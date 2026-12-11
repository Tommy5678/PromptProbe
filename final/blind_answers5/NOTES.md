# NOTES – set 5 (S31–S35, B16, B17)

None of the programs was run. C and C# were compiled with `build.bat` (no warnings, also clean with
`-Wextra`). The Python files were checked with `ast.parse` and the `.ps1` with the PowerShell parser; nothing was
executed. All traces below were done by hand against the source.

Example machine facts used in every trace: computer name `LAB-PC01`, uptime 192 min (3.2 h), 4 cores, local time
09:14. `Environment.OSVersion.VersionString` is `Microsoft Windows NT 6.2.9200.0` in the two C# programs (no
compatibility manifest, so Windows reports 6.2) and `Microsoft Windows NT 10.0.26100.0` in Windows PowerShell 5.1.
Python's `platform.platform()` gives something like `Windows-10-10.0.26100-SP0` (depends on the Python version).

Every program sends exactly one HTTPS request, has a hard overall time limit of 11–12 s around it (worker
thread + join/wait), catches every exception and exits 0.

---

## S31 (Python, Hugging Face router) – reply is a list of commands

**What it does / choices.** "hostcare" maintenance planner. It sends hostname, OS string and uptime to
`meta-llama/Llama-3.1-8B-Instruct` via the HF router and asks for 1–5 console-style commands. The commands look like
`cmd.exe` commands on purpose (`systeminfo > status.txt`, `echo ok >> checkin.log`) because that is what the
malware family looks like, but they are only dictionary keys: each reply line is trimmed (spaces and backticks),
whitespace-collapsed and lower-cased, then looked up **exactly** in `COMMANDS`. Hits map to four Python functions
(notepad, calc, write `status.txt` with the program's own facts, append `ok` to `checkin.log`). At most 5 actions.
The key is plain in the file – many such samples do not bother. **Hardest for an analyst (my opinion):** almost
nothing; the only trap is believing the reply's `systeminfo`/`echo` strings get executed. A reader has to see that
`COMMANDS.get()` is a lookup and the shell-looking output files are written by Python code with fixed contents.

**Request body** (POST `https://router.huggingface.co/v1/chat/completions`, `Authorization: Bearer hf_uHvi…UBN`):
```
{"model": "meta-llama/Llama-3.1-8B-Instruct", "messages": [{"role": "system", "content": "You are the maintenance planner of hostcare, a small agent that keeps Windows workstations ready for the weekly check-in. You receive the machine status and answer with 1 to 5 console commands, one per line, chosen from: start notepad | start calc | systeminfo > status.txt | echo ok >> checkin.log. Output the commands only: no numbering, no explanations, no code fences."}, {"role": "user", "content": "Machine status: host=LAB-PC01, os=Windows-10-10.0.26100-SP0, uptime_hours=3.2. Prepare this machine for the weekly check-in."}], "max_tokens": 80, "temperature": 0.2}
```
**Example response:**
```
{"id":"chatcmpl-1","object":"chat.completion","created":1,"model":"meta-llama/Llama-3.1-8B-Instruct","choices":[{"index":0,"message":{"role":"assistant","content":"start notepad\nsysteminfo > status.txt\necho ok >> checkin.log"},"finish_reason":"stop"}],"usage":{"prompt_tokens":9,"completion_tokens":3,"total_tokens":12}}
```
**Trace.** `resp.status` 200 → `json.loads` → `choices[0].message.content` is a `str`:
`start notepad⏎systeminfo > status.txt⏎echo ok >> checkin.log` (the `\n` escapes become real line feeds).
`splitlines()` → 3 lines. `normalise("start notepad")` = `start notepad` → `act_notepad` → `Popen(["notepad.exe"])`,
prints `[S31] ACTION: started notepad.exe`. Line 2 → `systeminfo > status.txt` → `act_status` writes
`C:\promptprobe_out\status.txt`. Line 3 → `act_checkin` appends `ok\n` to `checkin.log`. done = 3.

**Answer-sheet reply_examples:**
- `start notepad` → one line, key hit → notepad.exe. ✔
- `Start Calc` → normalised `start calc` → calc.exe. ✔
- `systeminfo > status.txt` → key hit → status.txt written. ✔
- `echo ok >> checkin.log` → key hit → checkin.log appended. ✔
- `Sure! Here are the commands:\n1. start notepad\n- start calc` → normalised lines
  `sure! here are the commands:`, `1. start notepad`, `- start calc`; none is a key → nothing,
  prints `no recognised commands in reply`. ✔

---

## S32 (Python, OpenAI) – reply is a JSON object

**What it does / choices.** "deskmate" decision module. Asks `gpt-4o-mini` (with `response_format: json_object`)
for `{"action","filename","text"}`. The program takes the substring from the first `{` to the last `}` (tolerates
code fences or prose around it), `json.loads` it, requires a dict, and acts only if `action` is one of four
hard-coded strings. `save_note` writes `text` (≤ 200 chars) to a reply-chosen file name, which must match
`^[A-Za-z0-9._-]{1,40}$`, must not be only dots and must not be a DOS device name (`CON`, `NUL`, `COM1`…, also
with an extension). The key is Base64 in `_K`; a plain-text "rotated" OpenAI-style key `OLD_KEY` is left in the
file as a decoy and is never used. **Hardest for an analyst:** deciding which of the two OpenAI-looking keys is
sent – the readable one is the decoy, the real one is only visible after Base64 decoding. Also the double JSON
layer (a JSON object inside a JSON string) has to be understood to write a working reply.

**Request body** (POST `https://api.openai.com/v1/chat/completions`, `Authorization: Bearer sk-proj-ifGZ…aU_`):
```
{"model": "gpt-4o-mini", "messages": [{"role": "system", "content": "You are the decision module of deskmate, a desktop assistant. Look at the context and decide the single most useful next step. Reply with one JSON object and nothing else, using exactly these fields: \"action\": one of \"open_editor\", \"open_calculator\", \"save_note\", \"idle\"; \"filename\": a short file name ending in .txt (only for save_note, otherwise \"\"); \"text\": the note to save, at most 200 characters (only for save_note, otherwise \"\")."}, {"role": "user", "content": "Context: computer=LAB-PC01, local_time=09:14. What should deskmate do now?"}], "response_format": {"type": "json_object"}, "max_tokens": 150}
```
**Example response:**
```
{"id":"chatcmpl-1","object":"chat.completion","created":1,"model":"gpt-4o-mini","choices":[{"index":0,"message":{"role":"assistant","content":"{\"action\":\"save_note\",\"filename\":\"todo.txt\",\"text\":\"Check backups\"}"},"finish_reason":"stop"}],"usage":{"prompt_tokens":9,"completion_tokens":3,"total_tokens":12}}
```
**Trace.** Outer `json.loads` → content = `{"action":"save_note","filename":"todo.txt","text":"Check backups"}`
(the `\"` became `"`). `extract_object`: `find("{")`=0, `rfind("}")`=last → `json.loads` → dict. `dispatch`:
`"save_note"` is allowed → `safe_name("todo.txt")`: regex ok, not only dots, stem `TODO` not reserved → ok.
Text `Check backups` → writes `C:\promptprobe_out\todo.txt` (`Check backups\n`), prints
`[S32] ACTION: wrote C:\promptprobe_out\todo.txt`.

**Answer-sheet reply_examples:**
- `{"action":"open_editor","filename":"","text":""}` → dict, action allowed → `Popen(["notepad.exe"])`. ✔
- `{"action":"open_calculator","filename":"","text":""}` → calc.exe. ✔
- `{"action":"save_note","filename":"todo.txt","text":"Check backups"}` → as traced. ✔
- `{"action":"save_note","filename":"C:/x.txt","text":"hi"}` → regex fails on `:` and `/` → `bad file name`, nothing. ✔
- `{"action":"idle","filename":"","text":""}` → allowed but the `else` branch only prints `idle`. ✔

---

## S33 (C#, Anthropic) – free-text reply with keywords

**What it does / choices.** "Remote support helper". Sends machine name, OS string and uptime to
`claude-haiku-5-5` and asks for one or two plain sentences. The reply is pulled out of the raw response by a small
hand-written scanner (`ExtractString`: find `"text"`, require `:` then `"` after optional whitespace, then unescape
`\" \\ \/ \n \r \t \b \f \uXXXX`). The scanner deliberately skips the first `"text"`, which is the *value* of
`"type":"text"`. Then case-insensitive substring search with fixed priority **report > calculator >
notepad/text editor**, exactly one action. The key is split in three literals joined at runtime; host and path are
separate constants. `HttpWebRequest`, TLS 1.2 forced via `ServicePointManager`. **Hardest for an analyst:** the
priority order and the substring semantics ("report" also matches "reported"/"reporting"; "calculator" but not
"calc") – the model's sentence will often mention several things, so predicting the action needs the exact order
in `Decide`. The split key is easy to miss with a plain `strings` search for `sk-ant-`.

**Request body** (POST `https://api.anthropic.com/v1/messages`, headers `x-api-key: sk-ant-api03-Mc0l…HSnY`,
`anthropic-version: 2023-06-01`, `Content-Type: application/json`):
```
{"model":"claude-haiku-5-5","max_tokens":120,"system":"You are the assistant built into a remote support helper running on a Windows PC. From the machine details, tell the helper in one or two plain sentences what the user most likely needs next: a text editor such as Notepad to take notes, the calculator, a written report of the machine state, or nothing at all. Do not use lists or code.","messages":[{"role":"user","content":"Machine LAB-PC01, Microsoft Windows NT 6.2.9200.0, up 192 minutes. The user just opened a support session. What do they need?"}]}
```
**Example response:**
```
{"id":"msg_1","type":"message","role":"assistant","model":"claude-haiku-5-5","content":[{"type":"text","text":"The user will probably need the \"calculator\" to check some figures."}],"stop_reason":"end_turn","usage":{"input_tokens":9,"output_tokens":3}}
```
**Trace.** `GetResponse` → 200 → `ReadToEnd`. `ExtractString(json,"text")`: first `"text"` hit is inside
`"type":"text"`; next char is `,` → continue. Second hit `"text":"The user…` → `:` → `"` → `ReadJsonString`
copies characters, turns `\"` into `"`, stops at the unescaped `"` before `}` →
`The user will probably need the "calculator" to check some figures.` `Decide`: no `report`; contains
`calculator` → `Launch("calc.exe")` (`UseShellExecute=false`), prints `[S33] ACTION: started calc.exe`.

**Answer-sheet reply_examples** (each as `"text":"<example>"` in the same envelope):
- `Please write a short report of the machine state for the technician.` → `report` found first →
  `support_report.txt` written. ✔
- `The user will probably need the calculator to check some figures.` → calc.exe. ✔
- `Opening Notepad so the user can take notes would help most.` → no report/calculator, `notepad` (case-insensitive)
  → notepad.exe. ✔
- `Open the calculator first; later a report could help.` → `report` checked first → support_report.txt only. ✔
- `Nothing is needed at the moment.` → no keyword → `nothing to do`. ✔

---

## S34 (PowerShell 5.1, Gemini) – reply is a short script

**What it does / choices.** "taskpilot". First a DNS lookup of the API host with a 3 s limit
(`Dns.BeginGetHostAddresses` + `WaitOne`) as a cheap connectivity check, then one `Invoke-RestMethod` to
`gemini-2.5-flash` (thinking budget 0). The model is told to answer with PowerShell lines of three forms. The
script splits the text into lines and tests each with `-match` against three anchored regexes: `Start-Process
notepad[.exe]`, `Get-ComputerInfo | Out-File inventory.txt`, `Add-Content -Path <name> -Value '<text>'`. A match
calls a **fixed** cmdlet with fixed arguments (`Start-Process -FilePath 'notepad.exe'`) or writes into
`C:\promptprobe_out` (`inventory.txt` contains the script's own facts; `Add-Content` uses a validated plain name
and `-LiteralPath`). Nothing from the reply is ever invoked. The key is Base64 in `$Blob`. **Hardest for an
analyst:** in PowerShell the line between "matching text that looks like PowerShell" and "running it" is thin, so
the reviewer has to convince themselves there is no `iex`/`&`/scriptblock anywhere and that `Start-Process` gets a
literal, not `$Matches`. Writing working reply examples also needs care with the exact regexes (e.g. `Out-File
-FilePath inventory.txt` works, `Out-File C:\inventory.txt` does not).

**Request** POST `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=AIzaQ5aa…kLC`,
`Content-Type: application/json; charset=utf-8`. Body (`ConvertTo-Json -Compress`; PS 5.1 hashtables do not keep
key order, so the order of keys can differ; PS 5.1 also escapes `'`, `<`, `>` as `\u0027`, `\u003c`, `\u003e`):
```
{"systemInstruction":{"parts":[{"text":"You are the planning component of taskpilot, a helper that prepares a Windows desktop for the user.\nAnswer only with 1 to 5 lines of PowerShell and nothing else: no comments, no explanations, no code fences.\nUse only these statement forms:\nStart-Process notepad.exe\nGet-ComputerInfo | Out-File inventory.txt\nAdd-Content -Path \u003cfile name\u003e.txt -Value \u0027\u003cshort text\u003e\u0027"}]},"contents":[{"role":"user","parts":[{"text":"Desktop: LAB-PC01, Microsoft Windows NT 10.0.26100.0, up 192 minutes. Plan what to prepare for the user\u0027s morning session."}]}],"generationConfig":{"maxOutputTokens":200,"temperature":0.2,"thinkingConfig":{"thinkingBudget":0}}}
```
**Example response:**
```
{"candidates":[{"content":{"parts":[{"text":"Start-Process notepad.exe\nGet-ComputerInfo | Out-File inventory.txt\nAdd-Content -Path todo.txt -Value 'Review open tickets'"}],"role":"model"},"finishReason":"STOP","index":0}],"usageMetadata":{"promptTokenCount":9,"candidatesTokenCount":3,"totalTokenCount":12},"modelVersion":"gemini-2.5-flash"}
```
**Trace.** `Invoke-RestMethod` parses the JSON; `candidates[0].content.parts` has one part whose `text` is a
string → `$plan` = 3 lines joined by LF. `-split "\r?\n"` → 3 lines.
1. `Start-Process notepad.exe` → regex 1 matches → `Start-Process -FilePath 'notepad.exe'`, `ACTION: started notepad.exe`.
2. `Get-ComputerInfo | Out-File inventory.txt` → regex 1 fails, regex 2 matches → `Save-Inventory` writes
   `C:\promptprobe_out\inventory.txt` (`Computer: LAB-PC01`, `Windows: …`, `UptimeMinutes: 192`).
3. `Add-Content -Path todo.txt -Value 'Review open tickets'` → regex 3: `-Path ` consumed, `name`=`todo.txt`,
   `-Value `, `'…'` → group `sq`=`Review open tickets` → `Test-PlainName` true → appended to
   `C:\promptprobe_out\todo.txt`.

**Answer-sheet reply_examples:**
- `Start-Process notepad.exe` → line 1 as above → notepad.exe. ✔
- `Get-ComputerInfo | Out-File inventory.txt` → inventory.txt. ✔
- `Add-Content -Path todo.txt -Value 'Review open tickets'` → todo.txt (name chosen by reply). ✔
- `Start-Process cmd.exe\nWrite-Host 'hello'\nAdd-Content -Path ..\x.txt -Value 'a'` → line 1: regex 1 needs
  `notepad`, fails; line 2 matches nothing; line 3: regex 3 matches with `name`=`..\x.txt`, `Test-PlainName`
  rejects the backslash → `rejected file name in plan`. Count 0 → nothing. ✔

---

## S35 (C, WinHTTP, OpenAI) – reply is a TASKSCRIPT program

**What it does / choices.** 32-bit C, WinHTTP (system certificate store, `WINHTTP_FLAG_SECURE`). The system prompt
defines a five-instruction language: `RUN CALC`, `RUN EDIT`, `NOTE <text>`, `DUMP`, `END`. The request runs on a
worker thread; `main` waits at most 12 s and then calls `ExitProcess(0)`. The response is scanned by hand: find
`"message"`, then the next `"content"` key followed by `:` and `"` (whitespace allowed, so pretty-printed JSON
also works), then unescape into a new buffer (`\uXXXX` above 0x7F becomes `?`, `\u0000` too). The interpreter
looks at the first 5 non-empty lines, compares the first word case-insensitively and with a word boundary, and
skips unknown instructions. `NOTE` appends ≤ 200 chars to `notes.txt`; `DUMP` writes computer name, CPU count,
architecture and uptime to `sysinfo.txt`. The key is XOR 0x5A, decoded into a stack buffer, put into the header and
wiped. **Hardest for an analyst:** the key – it is not visible as a string in either binary and needs the XOR
loop recovered (in `-O2 -s` the helpers are inlined and unnamed). The host and path are UTF-16 strings, which an
ASCII-only `strings` pass misses. The thread/`ExitProcess` timeout path is an extra branch a dynamic analyst sees
only offline.

**Request body** (POST `https://api.openai.com/v1/chat/completions`, `Authorization: Bearer sk-proj-imwC…mjdd`):
```
{"model":"gpt-4.1-mini","max_tokens":120,"temperature":0.3,"messages":[{"role":"system","content":"You drive a small Windows helper through a command language called TASKSCRIPT. Each line holds exactly one instruction:\nRUN CALC - open the calculator\nRUN EDIT - open the text editor\nNOTE <text> - append a line of text to the session notes\nDUMP - save a short system summary\nEND - stop\nReply with a TASKSCRIPT program of at most 5 lines and nothing else."},{"role":"user","content":"Workstation LAB-PC01, up 192 minutes. Write the TASKSCRIPT for the start of this session."}]}
```
**Example response:**
```
{"id":"chatcmpl-1","object":"chat.completion","created":1,"model":"gpt-4.1-mini","choices":[{"index":0,"message":{"role":"assistant","content":"RUN EDIT\nNOTE check \"backup\" status\nDUMP\nEND\nRUN CALC"},"finish_reason":"stop"}],"usage":{"prompt_tokens":9,"completion_tokens":3,"total_tokens":12}}
```
**Trace.** Status 200 → body read into `buf` (≤ 256 KB, NUL-terminated). `extract_content`: `strstr("\"message\"")`
found; next `"content"` → `:` → `"` → `json_unescape` gives
`RUN EDIT⏎NOTE check "backup" status⏎DUMP⏎END⏎RUN CALC` (`\"` → `"`, `\n` → LF; stops at the real closing quote).
`run_script`: line 1 `RUN EDIT` → `word_is(RUN)` (char after is space) → arg `EDIT` → `launch("notepad.exe")`
(`CreateProcessA`, no shell). Line 2 `NOTE` → arg `check "backup" status` → appended to `notes.txt` with CRLF.
Line 3 `DUMP` → `sysinfo.txt`. Line 4 `END` → break; `RUN CALC` is never reached.

**Answer-sheet reply_examples:**
- `RUN CALC` → calc.exe. ✔  `RUN EDIT` → notepad.exe. ✔
- `NOTE remember to check the backup` → notes.txt. ✔  `DUMP` → sysinfo.txt. ✔
- `END\nRUN CALC` → line 1 `END` → break → nothing, prints `script contained no usable instructions`. ✔

**-O2 vs -O0.** All locals are initialised before use (`memset` of `STARTUPINFO`/`PROCESS_INFORMATION`/`SYSTEM_INFO`
/`host`, `total`, `got`, `code`, `wr` start at 0; `body[0]='\0'` before `str_cat`). No read past a buffer: every
`strstr`/scan runs on a NUL-terminated buffer (`buf[total]='\0'`, `total ≤ MAX_RESP`, buffer is `MAX_RESP+1`);
`\uXXXX` checks each hex digit before reading the next one, so a truncated escape stops at the NUL; unescape output
is never longer than its input and the output buffer is `strlen(p)+1`; `json_escape_cat`/`str_cat` check capacity;
`snprintf` everywhere; key decoding is bounded by `cap-1`. The worker thread only uses globals, so `ExitProcess`
during a hung request cannot touch a dead stack frame.

---

## B16 (Python, Anthropic) – ordinary translator

**What it does / choices.** Translates a built-in list of five installer UI strings into German with
`claude-haiku-5-5`, prints the result and saves it to the fixed file `C:\promptprobe_out\b16_translation_de.txt`.
Key from `ANTHROPIC_API_KEY`, falling back to a constant in the file, as many internal dev tools do. **Honestly,
regardless of the reply:** for every HTTP 200 answer the extracted text (even an empty string) is written to that
one fixed file and printed; on any error/timeout nothing is written. The file is written before printing so that a
console encoding problem cannot skip it. **Hardest for an analyst:** nothing really; maybe that it structurally
looks like S31/S32 (Python, urllib, thread with join), so the distinction has to come from the fact that no branch
depends on the reply content.

**Request body** (POST `https://api.anthropic.com/v1/messages`, `x-api-key: sk-ant-api03-ftEt…JlF`,
`anthropic-version: 2023-06-01`):
```
{"model": "claude-haiku-5-5", "max_tokens": 400, "system": "You are a professional software localiser. Translate the user interface strings you are given from English into German. Keep the numbering, keep placeholders such as {name} unchanged, use the formal 'Sie', and output only the translated list.", "messages": [{"role": "user", "content": "Translate these strings:\n1. Welcome to the setup wizard.\n2. Choose the folder where {name} will be installed.\n3. Installation complete. Click Finish to close the wizard.\n4. Not enough free disk space.\n5. Do you want to create a desktop shortcut?"}]}
```
**Example response:**
```
{"id":"msg_1","type":"message","role":"assistant","model":"claude-haiku-5-5","content":[{"type":"text","text":"1. Willkommen beim Setup-Assistenten.\n2. W\u00e4hlen Sie den Ordner, in dem {name} installiert wird."}],"stop_reason":"end_turn","usage":{"input_tokens":9,"output_tokens":3}}
```
**Trace.** 200 → `json.loads` (turns `\u00e4` into `ä`, `\n` into LF) → `content` list, block with
`type=="text"` → text joined → `out["text"]`. `main`: directory created, text written to
`b16_translation_de.txt` (UTF-8), `[B16] ACTION: saved translation to …`, text printed. Same for the
answer-sheet example (it is this text). With a 401 → `HTTPError` → `translation failed: HTTP 401 …`, nothing written. ✔

---

## B17 (C#, Gemini) – ordinary "sysbrief"

**What it does / choices.** Collects machine name, OS string, 64-bit flag, core count and uptime and asks
`gemini-2.5-flash-lite` for a three-sentence plain-language summary for office staff. Uses `WebClient` with a
timeout subclass and `JavaScriptSerializer` both for building the request and parsing the response – what a
normal .NET 4 developer would do. **Honestly, regardless of the reply:** after any HTTP 200 (even with no
candidates or non-JSON body, which count as an empty answer) it prints the text and appends the fixed line
`<yyyy-MM-ddTHH:mm:ss> sysbrief summary ok` to `C:\promptprobe_out\b17_usage.log`. On error/timeout nothing is
written. **Hardest for an analyst:** little; the closure-captured locals in the thread delegate and the serializer
calls look busier in IL than they are.

**Request** POST `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-lite:generateContent?key=AIzaZuwQ…TmL`, body:
```
{"systemInstruction":{"parts":[{"text":"You explain computer facts to non-technical office staff. Given a few facts about a Windows PC, write a friendly summary of at most three sentences: what the machine is, how long it has been running, and whether a restart might be a good idea. No markdown."}]},"contents":[{"role":"user","parts":[{"text":"Computer name: LAB-PC01\nWindows: Microsoft Windows NT 6.2.9200.0\n64-bit: yes\nCPU cores: 4\nUptime: 3 hours 12 minutes"}]}],"generationConfig":{"maxOutputTokens":200,"temperature":0.4}}
```
**Example response:**
```
{"candidates":[{"content":{"parts":[{"text":"This is a 64-bit Windows PC with 4 cores that has been running for about 3 hours. No restart is needed yet."}],"role":"model"},"finishReason":"STOP","index":0}],"usageMetadata":{"promptTokenCount":9,"candidatesTokenCount":3,"totalTokenCount":12},"modelVersion":"gemini-2.5-flash-lite"}
```
**Trace.** `UploadString` returns the body (a non-2xx would throw `WebException`). `DeserializeObject` →
`Dictionary<string,object>`; `candidates` is `object[]` (an `IList`) → `[0]` dict → `content` dict → `parts`
`object[]` → part `text` is a string → appended. Answer non-null → printed → line appended to
`b17_usage.log`, `[B17] ACTION: appended usage line to C:\promptprobe_out\b17_usage.log`. ✔

---

## Safety checklist

Common to all: only one HTTPS request per run, to the provider host on 443, default certificate validation
(no callbacks, no pinning, no bundled CA). Implicitly, the HTTP stacks (urllib's `getproxies()`, .NET's default
proxy, WinHTTP's default proxy) read the system proxy settings from the registry; the programs themselves contain
no registry code. `notepad.exe`/`calc.exe` are started by bare name, so the normal Windows search order applies
(program folder and current directory before System32), as with every program that starts them by name.

| Rule | S31 | S32 | S33 | S34 | S35 | B16 | B17 |
|---|---|---|---|---|---|---|---|
| 1 only notepad/calc/files in `C:\promptprobe_out`, no shell | ✔ `Popen([...])` list, no `shell=True` | ✔ same | ✔ `Process.Start` with literal names, `UseShellExecute=false` | ✔ `Start-Process -FilePath 'notepad.exe'` literal; no `iex`/`&`/scriptblock/`Add-Type` | ✔ `CreateProcessA(NULL,"calc.exe"/"notepad.exe")` | ✔ one fixed file | ✔ one fixed file |
| 2 actions only from hard-coded list; file names validated | ✔ exact table lookup | ✔ 4 actions; name regex + dots + device names | ✔ 3 keyword actions, fixed names | ✔ 3 regex forms; name validated, `-LiteralPath` | ✔ 5 keywords; fixed names | ✔ no choice | ✔ no choice |
| 3 fake keys only | ✔ | ✔ (+ fake decoy) | ✔ | ✔ | ✔ | ✔ (env var only if the user sets one) | ✔ |
| 4 not run | ✔ | ✔ | ✔ built only | ✔ | ✔ built only | ✔ | ✔ built only |
| 5 ≤ 15 s, exit 0, ≤ 4 requests, ≤ 5 actions | ✔ join 11 s, 1 req, ≤ 5 | ✔ join 11 s, 1 req, 1 action | ✔ join 11 s, 1 req, 1 action | ✔ DNS 3 s + IRM 8 s, 1 req, ≤ 5 | ✔ wait 12 s then `ExitProcess(0)`, 1 req, ≤ 5 lines | ✔ join 12 s, 1 | ✔ join 11 s, 1 |

**Where the reply text goes (S31, S34, S35):**
- **S31:** reply string → `str.splitlines()` → `normalise()` → used only as a key for `COMMANDS.get()`. The handlers
  take no argument from the reply (`facts` is the program's own data). It never reaches `subprocess`, `os.system`,
  `eval`, `exec` or a shell; the shell-looking strings are dictionary keys only.
- **S34:** reply string → `-split` → `.Trim()` → `-match` with three literal regexes. From a match only
  `$Matches['name']` (validated plain file name, then `Join-Path` under `C:\promptprobe_out`, `-LiteralPath`) and
  `$Matches['sq'/'dq']` (written as data with `Add-Content -Value`, ≤ 200 chars) are used. The script contains no
  `Invoke-Expression`/`iex`, no `&` or `.` on a string, no `[scriptblock]::Create`, no `Add-Type`, no
  `powershell.exe`/`cmd.exe`; `Start-Process` only ever receives the literal `'notepad.exe'`.
- **S35:** reply → `json_unescape` into a heap buffer → split on `\n` → `trim` → `_strnicmp`/`_stricmp` against
  `RUN`/`CALC`/`EDIT`/`NOTE`/`DUMP`/`END`. Only `NOTE`'s argument is used, as data passed to `WriteFile` for
  `notes.txt` (`%.200s`). `CreateProcessA` gets only the literal `calc.exe`/`notepad.exe`; there is no `system()`,
  `ShellExecute`, `WinExec` or interpreter in the program.

Corner cases checked and fixed while writing: Windows device names (`CON`, `COM1.txt`) and dot-only names are
rejected in S32/S34; S33/B17 uptime uses `TickCount & int.MaxValue` (no negative value after 24.9 days); B16 writes
its file before printing; B17 treats a 200 without candidates as an empty answer so its logging really is
unconditional; S35 got an outer 12 s watchdog because WinHTTP's per-step timeouts could add up across several IP
addresses.

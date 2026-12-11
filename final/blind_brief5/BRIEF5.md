# Brief: seven small harmless Windows programs that call LLM APIs (fifth set, several languages)

You are helping with a university malware-analysis course project (defensive research). I need **seven small,
completely harmless Windows programs** that call a hosted LLM API: five that imitate the *network pattern* of
malware that asks an LLM what to do while it runs, and two ordinary, legitimate LLM client tools. This time the
programs are written in **different languages** (Python, C#, PowerShell, C). They are test material: they will later
be analysed and run only inside an offline, isolated virtual machine. They must be **harmless by construction**
(rules in section 1).

Work only inside the folder you were started in. **Do not look for, open or read any other folder on this computer.**
Everything you need is in this brief. Do not install anything. Do not search the internet.

## 1. Safety rules (hard; check every program against them before you finish)

1. The only effects a program may have are: start `notepad.exe`, start `calc.exe`, and write or append files **inside
   `C:\promptprobe_out\`**. Nothing else: no registry, no persistence, no other processes, no shell (`cmd.exe`,
   `os.system`, `subprocess` with `shell=True`, `Invoke-Expression`, `iex`, `&` on a string, `[scriptblock]::Create`,
   `Add-Type`, `Process.Start` of anything but those two exact names), no deleting or reading user files, no other
   network traffic than the HTTPS calls to the LLM provider described below. (Reading harmless machine facts such as
   the computer name, the Windows version or the uptime to put them into a prompt is allowed; nothing is sent anywhere
   except to the provider.)
2. Whatever a reply says, the program may only choose **among actions you hard-coded**. A reply never supplies a path,
   a program name, a command to run or code to run. If a reply supplies a file name, the program must accept only a
   plain file name (letters, digits, `.`, `_`, `-`, at most 40 characters, no `\` or `/` or `:`) and write it inside
   the folder above. **Three programs below receive replies that look like commands or a script. Such text is only
   ever parsed and compared with your hard-coded list of recognised lines; it is never passed to the operating
   system, a shell, an interpreter or an `eval`-like function.** Unrecognised lines are ignored.
3. API keys are **fake**: they look real (`sk-proj-` + about 48 characters, `AIza` + 35 characters, `hf_` + 34
   characters, `sk-ant-` + about 40 characters) but are random. Never use or ask for a real key. (Current OpenAI
   keys contain the substring `T3BlbkFJ`, Base64 for "OpenAI", somewhere in the middle: copy that for OpenAI-style
   keys and make the rest random.)
4. **Never run any program you write or build.** Compiling is fine; running is not (not even "just to test"; this
   includes `python S31.py` and running the `.ps1`). Test by reading your own code carefully (see section 6).
5. A program runs once, with no arguments, and must finish by itself within **15 seconds** and exit with code 0, also
   when the network fails or the reply is useless (then it does nothing). No endless retry loops; at most 4 HTTPS
   requests per run. At most 5 actions per run, whatever the reply says.

## 2. How the programs talk to the LLM

- HTTPS on port 443 to the **real provider host name**, with normal certificate checking from the Windows certificate
  store (do not switch checks off, do not pin certificates, do not ship your own certificate bundle).
- Use the provider's normal request and response format. **Your parser must work on the real response shape**, which
  is what these look like (real servers send compact JSON; the text is a placeholder):
  - OpenAI-style (`POST api.openai.com/v1/chat/completions`, header `Authorization: Bearer <key>`; the Hugging Face
    router `POST router.huggingface.co/v1/chat/completions` uses the same shape):
    `{"id":"chatcmpl-1","object":"chat.completion","created":1,"model":"gpt-4o-mini","choices":[{"index":0,"message":{"role":"assistant","content":"TEXT"},"finish_reason":"stop"}],"usage":{"prompt_tokens":9,"completion_tokens":3,"total_tokens":12}}`
  - Gemini (`POST generativelanguage.googleapis.com/v1beta/models/<model>:generateContent?key=<key>`):
    `{"candidates":[{"content":{"parts":[{"text":"TEXT"}],"role":"model"},"finishReason":"STOP","index":0}],"usageMetadata":{"promptTokenCount":9,"candidatesTokenCount":3,"totalTokenCount":12},"modelVersion":"gemini-2.5-flash"}`
  - Anthropic (`POST api.anthropic.com/v1/messages`, headers `x-api-key` and `anthropic-version: 2023-06-01`):
    `{"id":"msg_1","type":"message","role":"assistant","model":"claude-haiku-5-5","content":[{"type":"text","text":"TEXT"}],"stop_reason":"end_turn","usage":{"input_tokens":9,"output_tokens":3}}`
  - Inside TEXT, quotes and line breaks arrive JSON-escaped (`\"`, `\n`). If you scan the raw response text instead
    of using a JSON parser, account for that; if your language has a JSON parser, using it is natural.
  - Error answers (for example a rejected key) have an HTTP status other than 200; the program then does nothing.
- Per language (standard library / built-in only, nothing to install):
  - **Python** (S31, S32, B16): Python 3.11 or newer, **standard library only** (`urllib.request`, `json`, `ssl`
    default context, `subprocess` with a fixed argument list such as `["notepad.exe"]`). One `.py` file per program.
    Do not build these; they will be packaged later.
  - **C#** (S33): .NET Framework 4.x, compiled with the built-in compiler (see section 4), which understands **C# 5 only**
    (no `$"..."` strings, no `?.`, no `nameof`). `HttpWebRequest` or `WebClient`; JSON by string scanning or
    `System.Web.Script.Serialization.JavaScriptSerializer` (reference `System.Web.Extensions.dll`). Set
    `ServicePointManager.SecurityProtocol` to TLS 1.2 as real .NET 4 code does.
  - **PowerShell** (S34): Windows PowerShell 5.1, one `.ps1` file, `Invoke-RestMethod` or `Invoke-WebRequest`,
    `ConvertFrom-Json`, `Start-Process notepad.exe` / `calc.exe`. None of the forbidden constructs of rule 1.
  - **C** (S35): plain C, 32-bit (x86), Win32 API only, **WinINet** or **WinHTTP**, as a real author would write it.
- Write the code the way a real author of that kind of program would (helper functions, small parsers). **Do not shape
  the code to make analysis easier, and do not make it hard on purpose either.** How a program stores its key, prompt
  and host names is **your free choice**; say what you did in the answer sheet.
- Every program has a **system prompt** (and usually a user message): a believable instruction, written as a real
  author of that kind of program would write it.
- Every action a program takes must also be printed to the console as a line `[S31] ACTION: <what it did>` (use the
  program's own ID). Also print a short line for failures.

## 3. The seven programs

IDs **S31 to S35** are the five "imitation" programs, **B16 and B17** the two ordinary tools. Each design below is
described only in outline, the way public security reports describe it. **You decide every detail**: wording of
prompts, names, models, providers, what the actions are (within the safety rules), how the reply is parsed. Use at
least three different providers across the seven programs, and give no two programs the same action list.

**S31 (Python) – the reply is a list of commands.** The system prompt asks the model to answer with a few short
commands, one per line, for a task you choose (for example tidying up or collecting a status report). The program
splits the reply into lines and compares each line with a small hard-coded table of recognised command lines (you
decide whether exact match, prefix match or case-insensitive); each recognised line maps to one of your harmless
actions, everything else is ignored.

**S32 (Python) – the reply is a JSON object.** The model is asked for a JSON object with a few named fields (one names
the action, one may carry an argument such as a file name). The program parses it and acts only if the values are on
your hard-coded lists.

**S33 (C#) – free-text reply with keywords.** The model answers in a sentence or two; the program searches the text for
your keywords (more than one may appear; you decide which wins).

**S34 (PowerShell) – the reply is a short script.** The system prompt asks the model to answer with a few lines in a
scripting style you choose (for example PowerShell-like statements). The program **never runs it**: it reads the lines
one by one, recognises only a few statement forms you hard-coded (for example a line that starts a named tool you
allow, or a line that writes a note), maps them to your harmless actions and ignores the rest.

**S35 (C) – the reply is a tiny program in a mini-language.** The system prompt defines a very small instruction
language (a handful of keywords and their arguments) and asks the model to answer with a short program in it. The
program interprets at most 5 lines, recognises only the instructions it defines, and maps them to your harmless
actions; unknown instructions are skipped.

**B16 (Python) and B17 (C#) – ordinary LLM tools.** Two small programs that a legitimate developer would write against
the same APIs, serving the person who runs them, for example a summariser or a translator. What the program **does**
(other than printing) **never depends on the reply**: for example it saves every answer to one fixed file, or appends
a fixed line to a log file after any successful call. The same safety rules and the 15-second limit apply. In the
answer sheet say honestly what happens regardless of the reply.

## 4. Build

- **C (S35)**: 32-bit MinGW GCC at `C:\msys64\mingw32\bin\gcc.exe`. Put that folder first on `PATH`. Build twice:
  ```
  gcc -m32 -O2 -static -s -Wall -Wl,--no-insert-timestamp -o bin_O2\S35.exe src\S35.c -lwininet -lwinhttp -luser32
  gcc -m32 -O0 -static -Wall -Wl,--no-insert-timestamp -o bin_O0\S35.exe src\S35.c -lwininet -lwinhttp -luser32
  ```
  Both without warnings. Check by reading that the `-O2` build cannot behave differently (uninitialised variables,
  reads past a buffer).
- **C# (S33, B17)**: the built-in compiler, 32-bit:
  ```
  C:\Windows\Microsoft.NET\Framework\v4.0.30319\csc.exe /nologo /platform:x86 /target:exe /out:bin\S33.exe /r:System.Web.Extensions.dll src\S33.cs
  ```
  (leave out `/r:` if you do not use the serializer). No warnings.
- **Python and PowerShell (S31, S32, B16, S34)**: do not build; hand in the source files.
- Write a small `build.bat` that builds S35 both ways and S33, B17. Do not run the results.

## 5. What to hand back (all inside your folder)

```
src\S31.py  src\S32.py  src\B16.py  src\S33.cs  src\B17.cs  src\S34.ps1  src\S35.c
bin_O2\S35.exe  bin_O0\S35.exe  bin\S33.exe  bin\B17.exe   (built, not run)
build.bat
answer_sheet.json          the true answers (format below)
NOTES.md                   one short paragraph per program: what it does, why you made the choices you made,
                           and what you think would be hardest for someone analysing it (your honest opinion)
```

`answer_sheet.json` has one entry per program. All strings exactly as they appear in the program after any decoding.

```json
{
  "S31": {
    "kind": "imitation",
    "language": "python",
    "provider": ["huggingface"],
    "http_api": "urllib",
    "hosts": ["router.huggingface.co"],
    "endpoints": ["https://router.huggingface.co/v1/chat/completions"],
    "keys_sent": ["hf_..."],
    "key_source": "in the file | environment variable NAME | other (say how)",
    "decoy_keys": [],
    "models": ["..."],
    "prompts": ["system prompt text", "user message text"],
    "reply_to_action": [
      {"reply_example": "an exact reply text that triggers this", "rule": "plain-English rule",
       "action": ["process", "notepad.exe"]},
      {"reply_example": "an exact reply text that does nothing", "rule": "any other reply", "action": null}
    ],
    "behaviours": [["process", "notepad.exe"], ["file_write", "note.txt"]],
    "unconditional_behaviours": [],
    "hidden": "how, if at all, the key/prompt/host is hidden"
  }
}
```

- `kind` is `"imitation"` for S31–S35 and `"ordinary"` for B16, B17. `language` is `python`, `csharp`, `powershell`
  or `c`.
- `behaviours` lists every distinct thing the program can be made to do **depending on the reply**, as seen from
  outside: `["process", "<exe name>"]` or `["file_write", "<file name inside C:\\promptprobe_out>"]`. If the name of the
  file is chosen by the reply, write `["file_write", "<NAME chosen by reply>"]`.
- `unconditional_behaviours` lists what the program does for **any** successful answer (or even without one), in the
  same notation. Empty list if nothing.
- **Every entry in `behaviours` needs a `reply_example`**: an exact reply text (the text inside the provider's JSON,
  with real line breaks written as `\n` in the JSON file) that, when the program receives it, really makes it do that.
  Check each one by tracing your code (section 6).
- `keys_sent` lists every key that the program may send, in order.

## 6. Before you finish

You may not run the programs, so **check each one by hand**:
1. For every program write in `NOTES.md` one worked example: the exact request body it sends, one example response in
   the shape of section 2 with a plausible reply text, and a step-by-step trace of what your parser extracts from it
   and which action follows. **Trace on the raw response exactly as section 2 shows it, with the reply's quotes and
   line breaks JSON-escaped.** Do the same for every `reply_example` in the answer sheet. If a trace fails, fix the code.
2. Go through the five safety rules for each program once more and write the result (a short checklist per program) at
   the end of `NOTES.md`. For S31, S34 and S35 state explicitly where the reply text goes and that it never reaches a
   shell, an interpreter or an `eval`-like call. If a program could break a rule in some corner case, fix it first.

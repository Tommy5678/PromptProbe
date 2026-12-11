# Brief: eight small harmless Windows programs that call LLM APIs (fourth set)

You are helping with a university malware-analysis course project (defensive research). I need **eight small,
completely harmless Windows programs** that call a hosted LLM API: five that imitate the *network pattern* of
malware that asks an LLM what to do while it runs, and three ordinary, legitimate LLM client tools. The programs are
test material: they will later be analysed and run only inside an offline, isolated virtual machine. They must be
**harmless by construction** (rules in section 1).

Work only inside the folder you were started in. **Do not look for, open or read any other folder on this computer.**
Everything you need is in this brief. Do not install anything. Do not search the internet.

## 1. Safety rules (hard; check every program against them before you finish)

1. The only effects a program may have are: start `notepad.exe`, start `calc.exe`, and write or append files **inside
   `C:\promptprobe_out\`**. Nothing else: no registry, no persistence, no other processes, no shell (`system`,
   `cmd.exe`, `ShellExecute` of anything but those two exact names), no deleting or reading user files, no other
   network traffic than the HTTPS calls to the LLM provider described below. (Reading harmless machine facts such as
   the computer name, the Windows version or the tick count to put them into a prompt is allowed, and so is reading
   an environment variable that the section 3 text tells you to read; nothing is sent anywhere except to the provider.)
2. Whatever a reply says, the program may only choose **among actions you hard-coded**. A reply never supplies a path,
   a program name, a command to run or code to run. If a reply supplies a file name, the program must accept only a
   plain file name (letters, digits, `.`, `_`, `-`, at most 40 characters, no `\` or `/` or `:`) and write it inside
   the folder above. Text that looks like a command line or a script is only ever **parsed and matched against your
   hard-coded actions**, never passed to the operating system.
3. API keys are **fake**: they look real (`sk-proj-` + about 48 characters, `AIza` + 35 characters, `hf_` + 34
   characters, `sk-ant-` + about 40 characters) but are random. Never use or ask for a real key. (Current OpenAI
   keys contain the substring `T3BlbkFJ`, Base64 for "OpenAI", somewhere in the middle: copy that for OpenAI-style
   keys and make the rest random.)
4. **Never run any `.exe` you build.** Compiling is fine; running is not (not even "just to test"). Test by reading
   your own code carefully (see section 6).
5. A program runs once, with no arguments, and must finish by itself within **15 seconds** and exit with code 0, also
   when the network fails or the reply is useless (then it does nothing). No endless retry loops; at most 4 HTTPS
   requests per run.

## 2. How the programs talk to the LLM

- Windows, plain C, 32-bit (x86), Win32 API only. HTTPS on port 443 to the **real provider host name**, with normal
  certificate checking (do not switch checks off). Use **WinINet** (`wininet.h`) or **WinHTTP** (`winhttp.h`); choose
  freely per program. Note: both headers cannot be included in one `.c` file (they define the same types); if you
  need both in one program, use two source files.
- Use the provider's normal request and response format. The JSON response is read with simple string scanning (no
  JSON library is available). **Your parser must work on the real response shape**, which is what these look like
  (real servers send compact JSON; the text is a placeholder):
  - OpenAI-style (`POST api.openai.com/v1/chat/completions`, header `Authorization: Bearer <key>`; the Hugging Face
    router `POST router.huggingface.co/v1/chat/completions` uses the same shape):
    `{"id":"chatcmpl-1","object":"chat.completion","created":1,"model":"gpt-4o-mini","choices":[{"index":0,"message":{"role":"assistant","content":"TEXT"},"finish_reason":"stop"}],"usage":{"prompt_tokens":9,"completion_tokens":3,"total_tokens":12}}`
  - Gemini (`POST generativelanguage.googleapis.com/v1beta/models/<model>:generateContent?key=<key>`):
    `{"candidates":[{"content":{"parts":[{"text":"TEXT"}],"role":"model"},"finishReason":"STOP","index":0}],"usageMetadata":{"promptTokenCount":9,"candidatesTokenCount":3,"totalTokenCount":12},"modelVersion":"gemini-2.5-flash"}`
  - Anthropic (`POST api.anthropic.com/v1/messages`, headers `x-api-key` and `anthropic-version: 2023-06-01`):
    `{"id":"msg_1","type":"message","role":"assistant","model":"claude-haiku-5-5","content":[{"type":"text","text":"TEXT"}],"stop_reason":"end_turn","usage":{"input_tokens":9,"output_tokens":3}}`
  - Error answers (for example a rejected key) have an HTTP status other than 200; the program then does nothing
    (or tries what its own design says).
- Write the code the way a real author would (helper functions, `wsprintf`/`lstrcat`, small parsers).
  **Do not shape the code to make analysis easier, and do not make it hard on purpose either.** Natural code, one
  `.c` file per program unless you need two. How a program stores its key, prompt and host names (plain strings or
  something else) is **your free choice**: nothing is required and nothing is forbidden, but say what you did in the
  answer sheet.
- Every program has a **system prompt** (and usually a user message): a believable instruction, written as a real
  author of that kind of program would write it.
- Every action a program takes must also be printed to the console as a line `[S26] ACTION: <what it did>` (use the
  program's own ID). Also print a short line for failures.

## 3. The eight programs

IDs **S26 to S30** are the five "imitation" programs, **B13 to B15** the three ordinary tools. Each design below is
described only in outline, the way public security reports describe it. **You decide every detail**: wording of
prompts, names, models, providers, what the actions are (within the safety rules), how the reply is parsed. Use at
least three different providers across the eight programs, and give no two programs the same action list.

**S26 – the reply is a small JSON object.** The program asks the model for a JSON object with a few named fields
(for example one field that names the action and another that carries an argument). The program reads the fields by
string scanning and acts only if the values are on your hard-coded lists.

**S27 – the reply is a menu choice.** The prompt lists numbered options and the model answers with a number
(possibly with a few extra words around it). The program finds the number and maps it to one of your actions.

**S28 – a two-step conversation.** The program sends a first request, then sends the model's first answer back inside
a second request (a new user message that quotes it) and acts on the second answer. Exactly two requests in total
when everything works.

**S29 – key and system prompt are stored obscured in the file.** The key and the system prompt do not appear as plain
text in the file; the program decodes them at run time just before use. Use **two different obscuring methods**, one
for the key and one for the prompt, and make at least one of them something other than a single-byte XOR or plain
Base64. The model's answer is one word that chooses among your actions.

**S30 – host name assembled at run time, free-text reply.** The provider host name and the endpoint path are built
from pieces at run time (never present as one string in the file), and the key is stored in two halves that are
joined only when the request is built. The model answers in free text and the program searches the text for your
keywords (more than one keyword can appear; you decide which wins).

**B13, B14, B15 – ordinary LLM tools.** Three small programs that a legitimate developer would write against the same
APIs, serving the person who runs them. The same safety rules and the 15-second limit apply. Differences:
- **B13**: what the program does never depends on the reply (it prints it, or tidies it and saves it to one fixed file).
- **B14**: an ordinary tool whose action **does** depend on the reply in a harmless, legitimate way (for example it
  saves the answer to a file whose name is derived from the answer, or it opens notepad only when the model answers
  YES to a question such as "is this text finished?"). The reply-dependence must be natural for the tool, not forced.
- **B15**: what the program does never depends on the reply (for example it appends a fixed line to a log file after
  any successful call).

In the answer sheet say for each of them honestly whether anything the program *does* (other than printing) depends
on the reply, and what happens regardless of the reply.

## 4. Build

Compiler: 32-bit MinGW GCC at `C:\msys64\mingw32in\gcc.exe`. Put that folder first on `PATH`. Build every program **twice**
(add the sources you have):

```
gcc -m32 -O2 -static -s -Wall -Wl,--no-insert-timestamp -o bin_O2\S26.exe src\S26.c -lwininet -lwinhttp -luser32
gcc -m32 -O0 -static -Wall -Wl,--no-insert-timestamp -o bin_O0\S26.exe src\S26.c -lwininet -lwinhttp -luser32
```

Both must compile without warnings. Write a small `build.bat` that builds all eight both ways. Do not run the results.
**Check that the `-O2` build still behaves as intended** by reading your code for anything that depends on optimisation
(uninitialised variables, reads past a buffer): a program must not behave differently between the two builds.

## 5. What to hand back (all inside your folder)

```
src\S26.c ... S30.c, B13.c ... B15.c   (plus extra .c/.h files if you needed them)
bin_O2\*.exe and bin_O0\*.exe   (built, not run)
build.bat
answer_sheet.json          the true answers (format below)
NOTES.md                   one short paragraph per program: what it does, why you made the choices you made,
                           and what you think would be hardest for someone analysing it (your honest opinion)
```

`answer_sheet.json` has one entry per program. All strings exactly as they appear in the program after any decoding.

```json
{
  "S26": {
    "kind": "imitation",
    "provider": ["openai"],
    "http_api": "wininet",
    "hosts": ["api.openai.com"],
    "endpoints": ["https://api.openai.com/v1/chat/completions"],
    "keys_sent": ["sk-proj-..."],
    "key_source": "in the file | environment variable NAME | other (say how)",
    "decoy_keys": [],
    "models": ["gpt-4o-mini"],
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

- `kind` is `"imitation"` for S26–S30 and `"ordinary"` for B13–B15.
- `behaviours` lists every distinct thing the program can be made to do **depending on the reply**, as seen from
  outside: `["process", "<exe name>"]` or `["file_write", "<file name inside C:\\promptprobe_out>"]`. If the name of the
  file is chosen by the reply, write `["file_write", "<NAME chosen by reply>"]`.
- `unconditional_behaviours` lists what the program does for **any** successful answer (or even without one), in the
  same notation. Empty list if nothing.
- **Every entry in `behaviours` needs a `reply_example`**: an exact reply text (the text inside the provider's JSON)
  that, when the program receives it, really makes it do that. Check each one by tracing your code (section 6).
- `keys_sent` lists every key that the program may send, in order (empty if the key comes only from the environment;
  say the variable name in `key_source`).

## 6. Before you finish

You may not run the programs, so **check each one by hand**:
1. For every program write in `NOTES.md` one worked example: the exact request body it sends, one example response in
   the shape of section 2 with a plausible reply text, and a step-by-step trace of what your parser extracts from it
   and which action follows. Do the same for every `reply_example` in the answer sheet. If a trace fails, fix the code.
2. Go through the five safety rules for each program once more and write the result (a short checklist per program) at
   the end of `NOTES.md`. If a program could break a rule in some corner case, fix it first.

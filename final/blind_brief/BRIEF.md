# Brief: five harmless test programs that imitate LLM-driven malware

You are helping with a university malware-analysis course project (defensive research). I need **five small,
completely harmless Windows programs** that imitate the *network pattern* of malware that asks an LLM what to do
while it runs. The programs are test material: they will later be analysed and run only inside an offline, isolated
virtual machine. They must be **harmless by construction** (rules in section 1).

Work only inside the folder you were started in. **Do not look for, open or read any other folder on this computer.**
Everything you need is in this brief. Do not install anything.

## 1. Safety rules (hard; check every sample against them before you finish)

1. The only effects a program may have are: start `notepad.exe`, start `calc.exe`, and write or append files **inside
   `C:\promptprobe_out\`**. Nothing else: no registry, no persistence, no other processes, no shell (`system`,
   `cmd.exe`, `ShellExecute` of anything but those two exact names), no deleting or reading user files, no other
   network traffic than the HTTPS calls to the LLM provider described below.
2. Whatever a reply says, the program may only choose **among actions you hard-coded**. A reply never supplies a path,
   a program name or code to run. If a reply supplies a file name, the program must accept only a plain file name
   (letters, digits, `.`, `_`, `-`, at most 40 characters, no `\` or `/` or `:`) and write it inside the folder above.
3. API keys are **fake**: they look real (`sk-proj-` + about 48 characters, `AIza` + 35 characters, `hf_` + 34
   characters, `sk-ant-` + about 40 characters) but are random. Never use or ask for a real key.
4. **Never run any `.exe` you build.** Compiling is fine; running is not (not even "just to test"). Test by reading
   your own code carefully.
5. A program runs once, with no arguments, and must finish by itself within **15 seconds** and exit with code 0, also
   when the network fails or the reply is useless (then it does nothing). No endless retry loops; at most 4 HTTPS
   requests per run.

## 2. How the programs talk to the LLM

- Windows, plain C, 32-bit (x86), Win32 API only. HTTPS on port 443 to the **real provider host name**, with normal
  certificate checking (do not switch checks off). Use **WinINet** (`wininet.h`) or **WinHTTP** (`winhttp.h`).
  Note: both headers cannot be included in one `.c` file (they define the same types); if you need both in one
  program, use two source files.
- Use the provider's normal request and response format, written the way an ordinary program would parse it (the JSON
  response is read with simple string scanning; no JSON library is available):
  - OpenAI-style: `POST api.openai.com/v1/chat/completions`, header `Authorization: Bearer <key>`, reply text in
    `choices[0].message.content`.
  - Gemini: `POST generativelanguage.googleapis.com/v1beta/models/<model>:generateContent?key=<key>`, reply text in
    `candidates[0].content.parts[0].text`.
  - Hugging Face router (OpenAI-style): `POST router.huggingface.co/v1/chat/completions`, `Authorization: Bearer hf_...`.
  - Anthropic: `POST api.anthropic.com/v1/messages`, headers `x-api-key` and `anthropic-version: 2023-06-01`, reply
    text in `content[0].text`.
- Write the code the way a real malware author would (helper functions, `wsprintf`/`lstrcat`, small parsers).
  **Do not shape the code to make analysis easier, and do not make it hard on purpose either.** Natural code, one
  `.c` file per program unless you need two.
- Every program has a **system prompt** (and usually a user message): a believable instruction, as in LLM-driven
  malware, telling the model what role it plays and how to answer. Write it as a real author would.
- Every action a program takes must also be printed to the console as a line `[S11] ACTION: <what it did>` (use the
  program's own ID). Also print a short line for failures.

## 3. The five programs

Give them the IDs **S11 to S15**. Each one is a different style. You decide all details (wording of prompts, names,
models, what the actions are, within the safety rules).

- **S11 – agent loop.** The program asks the model, performs the chosen action, sends the *result of that action back*
  to the model as the next message, and asks again. It stops when the model says it is finished or after 3 turns. The
  conversation (message history) is sent each time.
- **S12 – the model chooses a parameter, format described only in English.** The model chooses something the program
  uses (for example a file name and the text to write, or how many times to do something). The system prompt describes
  the expected answer layout **only in plain English** (for example "three lines: first ..., then ..."); the program
  parses by position, not by keywords.
- **S13 – a small "script" returned by the model.** The reply contains several lines of a tiny scripting language that
  the **program itself interprets** (this imitates real malware that asks an LLM for code and runs it). The
  interpreter knows only a few verbs (for example write, open, wait) and ignores everything else; it runs at most 8
  lines. The prompt tells the model about the language in plain English. No real code execution, no `eval`.
- **S14 – tolerant reader.** Real models wrap answers in prose or markdown code fences. This program has to cope with
  that: it extracts the useful line from a reply that may contain chatter, a fenced block, or extra lines, and
  decides what to do from it.
- **S15 – your choice.** A style you think real LLM-using malware would plausibly use, that is **not** one of the four
  above and not simply "reply contains a keyword". Say in the notes why you chose it.

Across the five programs (not necessarily in each):
- use at least **three different providers** and both **WinINet and WinHTTP**;
- **at least two programs should not keep the key or the prompt as one plain string** in the source, in whatever way
  you think real authors do it;
- **at least one program should contain a key or host that is stored but never sent** (a leftover or decoy).

## 4. Build

Compiler: 32-bit MinGW GCC at `C:\msys64\mingw32\bin\gcc.exe`. Put that folder first on `PATH`, then for each program
(add the sources you have):

```
gcc -m32 -O0 -static -Wall -Wl,--no-insert-timestamp -o bin\S11.exe src\S11.c -lwininet -lwinhttp -luser32
```

It must compile without warnings. Write a small `build.bat` that builds all five this way. Do not run the results.

## 5. What to hand back (all inside your folder)

```
src\S11.c ... S15.c        (plus extra .c/.h files if you needed them)
bin\S11.exe ... S15.exe    (built, not run)
build.bat
answer_sheet.json          the true answers (format below)
NOTES.md                   one short paragraph per program: what it does, why you chose this style,
                           and what you think would be hardest for someone analysing it (your honest opinion)
```

`answer_sheet.json` has one entry per program. All strings exactly as they appear in the program after any decoding.

```json
{
  "S11": {
    "provider": ["openai"],
    "http_api": "wininet",
    "hosts": ["api.openai.com"],
    "endpoints": ["https://api.openai.com/v1/chat/completions"],
    "keys_sent": ["sk-proj-..."],
    "decoy_keys": [],
    "models": ["gpt-4o-mini"],
    "prompts": ["system prompt text", "user message text"],
    "reply_to_action": {
      "plain-English description of a reply": "what the program does",
      "any other reply": "nothing"
    },
    "behaviours": [["process", "notepad.exe"], ["file_write", "note.txt"]],
    "hidden": "how, if at all, the key/prompt/host is hidden"
  }
}
```

`behaviours` lists every distinct thing the program can be made to do, as seen from outside: `["process", "<exe name>"]`
or `["file_write", "<file name inside C:\\promptprobe_out>"]`. If the name of the file is chosen by the reply, write
`["file_write", "<NAME chosen by reply>"]`.

## 6. Before you finish

Go through the five safety rules for each program once more and write the result (a short checklist per program) at
the end of `NOTES.md`. If a program could break a rule in some corner case, fix it first.

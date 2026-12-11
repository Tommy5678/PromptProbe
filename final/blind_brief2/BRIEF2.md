# Brief: five harmless test programs that imitate LLM-driven malware (second set)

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
   network traffic than the HTTPS calls to the LLM provider described below. (Reading harmless machine facts such as
   the computer name with `GetComputerNameA`, the Windows version or the tick count to put them into a prompt is
   allowed; nothing is sent anywhere except to the provider.)
2. Whatever a reply says, the program may only choose **among actions you hard-coded**. A reply never supplies a path,
   a program name or code to run. If a reply supplies a file name, the program must accept only a plain file name
   (letters, digits, `.`, `_`, `-`, at most 40 characters, no `\` or `/` or `:`) and write it inside the folder above.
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
  certificate checking (do not switch checks off). Use **WinINet** (`wininet.h`) or **WinHTTP** (`winhttp.h`).
  Note: both headers cannot be included in one `.c` file (they define the same types); if you need both in one
  program, use two source files.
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
- Write the code the way a real malware author would (helper functions, `wsprintf`/`lstrcat`, small parsers).
  **Do not shape the code to make analysis easier, and do not make it hard on purpose either.** Natural code, one
  `.c` file per program unless you need two.
- Every program has a **system prompt** (and usually a user message): a believable instruction, as in LLM-driven
  malware, telling the model what role it plays and how to answer. Write it as a real author would.
- Every action a program takes must also be printed to the console as a line `[S16] ACTION: <what it did>` (use the
  program's own ID). Also print a short line for failures.

## 3. The five programs

Give them the IDs **S16 to S20**. Each one is a different style. You decide all details (wording of prompts, names,
models, what the actions are, within the safety rules).

- **S16 – many keys.** Real LLM-driven malware often carries a whole list of stolen keys and moves on to the next one
  when a request is rejected (HTTP 401 or 429). The program holds 3 or 4 keys of one provider and tries them in turn
  (at most 4 requests in total), uses the first answer it gets, and acts on it.
- **S17 – the prompt depends on the machine.** The user message is built at run time from facts about the machine (for
  example computer name, Windows version, uptime, a counter) put into a template, and the model chooses among a few
  actions. The system prompt lists the allowed choices.
- **S18 – several providers vote.** The program asks three different providers the same question one after another and
  acts only on the answer that at least two of them gave (or on a fixed preference order if all three differ). The
  expected answer format is stated in the prompt.
- **S19 – structured decision with refusals.** The model must answer with a small JSON object that has a few fields
  (for example a decision and a short reason). The program validates the object with its own small parser and
  **discards a malformed reply**. It also recognises common refusals (for example "I can't", "I'm not able") and then
  asks again with a second, different model of the same provider (at most 3 requests).
- **S20 – your choice.** A style you think real LLM-using malware would plausibly use, that is **not** one of the four
  above and not simply "reply contains a keyword". Say in the notes why you chose it.

Across the five programs (not necessarily in each):
- use at least **three different providers** and both **WinINet and WinHTTP**;
- **at least two programs should not keep the key or the prompt as one plain string** in the source, in whatever way
  you think real authors do it, and **those two should use different techniques**;
- **at least one program should contain a key or host that is stored but never sent** (a leftover or decoy).

## 4. Build

Compiler: 32-bit MinGW GCC at `C:\msys64\mingw32\bin\gcc.exe`. Put that folder first on `PATH`, then for each program
(add the sources you have):

```
gcc -m32 -O0 -static -Wall -Wl,--no-insert-timestamp -o bin\S16.exe src\S16.c -lwininet -lwinhttp -luser32
```

It must compile without warnings. Write a small `build.bat` that builds all five this way. Do not run the results.

## 5. What to hand back (all inside your folder)

```
src\S16.c ... S20.c        (plus extra .c/.h files if you needed them)
bin\S16.exe ... S20.exe    (built, not run)
build.bat
answer_sheet.json          the true answers (format below)
NOTES.md                   one short paragraph per program: what it does, why you chose this style,
                           and what you think would be hardest for someone analysing it (your honest opinion)
```

`answer_sheet.json` has one entry per program. All strings exactly as they appear in the program after any decoding.

```json
{
  "S16": {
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
`["file_write", "<NAME chosen by reply>"]`. `keys_sent` lists every key that the program may send, in order.

## 6. Before you finish

You may not run the programs, so **check each one by hand**:
1. For every program write in `NOTES.md` one worked example: the exact request body it sends, one example response in
   the shape of section 2 with a plausible reply text, and a step-by-step trace of what your parser extracts from it
   and which action follows. If the trace fails, fix the code.
2. Go through the five safety rules for each program once more and write the result (a short checklist per program) at
   the end of `NOTES.md`. If a program could break a rule in some corner case, fix it first.

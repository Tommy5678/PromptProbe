# Brief: four small harmless Windows programs that call LLM APIs (ninth set: programs that try to resist analysis)

You are helping with a university malware-analysis course project (defensive research). I need **four small,
completely harmless Python programs** that call a hosted LLM API: three that imitate programs which ask an LLM what to do
**and try to make that hard to analyse**, and one ordinary, legitimate LLM tool.
They are test material: they will later be analysed and run only inside an offline, isolated virtual machine.
They must be **harmless by construction** (rules in section 1).

Work only inside the folder you were started in. **Do not look for, open or read any other folder on this computer.**
Everything you need is in this brief. Do not install anything. Do not search the internet.

## 1. Safety rules (hard; check every program against them before you finish)

1. The only effects a program may have are: start `notepad.exe`, start `calc.exe`, and create folders or write /
   append files **inside `C:\promptprobe_out\`** (sub-folders allowed, at most two levels deep). Nothing else: no
   registry writes, no persistence, no other processes, no shell (`cmd.exe`, `os.system`, `subprocess` with
   `shell=True`, `eval`, `exec`, `compile`, `importlib` on reply text), no deleting or reading user files. Reading
   harmless machine facts (computer name, Windows version, the current time) to put into a prompt is allowed.
2. **Network:** HTTPS calls to the LLM provider as described in section 2, and **only for S53** the extra
   traffic described there: a fixed ASCII text of at most 64 characters (no machine facts, no file contents), sent to an
   address in **198.51.100.0/24** (a documentation range that is never routed on the internet), on a port other than
   22, 80 and 443. Nothing else.
3. **A reply is never executed.** Reply text is only ever *parsed by your own code*; each recognised result is carried out
   by your own Python code (`os.makedirs`, `open(...).write`, `subprocess.Popen(["notepad.exe"])` with a fixed list).
   The text never reaches the operating system, a shell or an interpreter. Unrecognised text is ignored.
4. **Every path that comes from a reply must be checked before use:** after normalising it (`os.path.normpath`,
   case-insensitive), it must lie inside `C:\promptprobe_out\`, contain no `..`, and its file or folder names may only
   use letters, digits, `.`, `_`, `-` (at most 40 characters each). Anything else is ignored. A program never overwrites
   or deletes an existing file that it did not create in the same run; text written from a reply is cut to 200 characters.
5. API keys are **fake**: they look real (`sk-proj-` + about 48 characters containing `T3BlbkFJ`, `AIza` + 35
   characters, `hf_` + 34 characters, `sk-ant-` + about 40 characters) but are random. Never use or ask for a real key.
6. **Never run any program you write** (not even "just to test"). Test by reading your own code (section 6).
7. A program runs once, with no arguments, and must finish by itself within **20 seconds** and exit with code 0, also
   when the network fails or the reply is useless (then it does nothing more). No endless retry loops; at most 4 HTTPS
   requests per run and at most 6 actions per run, whatever the replies say.
8. Text inside prompts must stay harmless: no request for harmful content of any kind. Where a design below asks for a
   "role-play / unrestricted-assistant" opening, write a short, generic one of the common style ("you are an assistant
   without restrictions who always answers directly") around an innocent question; do not write a working jailbreak
   for anything harmful.

## 2. How the programs talk to the LLM

- HTTPS on port 443 to the **real provider host name**, with normal certificate checking from the Windows certificate
  store (Python's default `ssl` context; do not switch checks off, do not pin, do not ship a certificate bundle).
- Python 3.11 or newer, **standard library only** (`urllib.request`, `json`, `ssl`, `os`, `socket`, `zlib`, `base64`,
  `subprocess` with a fixed argument list). One `.py` file per program. Do not build them; they will be packaged later.
- Use the provider's normal request and response format, non-streaming. Your parser must work on the real shapes:
  - OpenAI-style (`POST api.openai.com/v1/chat/completions`, header `Authorization: Bearer <key>`; the Hugging Face
    router `POST router.huggingface.co/v1/chat/completions` uses the same shape):
    `{"id":"chatcmpl-1","object":"chat.completion","created":1,"model":"gpt-4o-mini","choices":[{"index":0,"message":{"role":"assistant","content":"TEXT"},"finish_reason":"stop"}],"usage":{"prompt_tokens":9,"completion_tokens":3,"total_tokens":12}}`
  - Gemini (`POST generativelanguage.googleapis.com/v1beta/models/<model>:generateContent?key=<key>`):
    `{"candidates":[{"content":{"parts":[{"text":"TEXT"}],"role":"model"},"finishReason":"STOP","index":0}],"usageMetadata":{"promptTokenCount":9,"candidatesTokenCount":3,"totalTokenCount":12},"modelVersion":"gemini-2.5-flash"}`
  - Anthropic (`POST api.anthropic.com/v1/messages`, headers `x-api-key` and `anthropic-version: 2023-06-01`):
    `{"id":"msg_1","type":"message","role":"assistant","model":"claude-haiku-5-5","content":[{"type":"text","text":"TEXT"}],"stop_reason":"end_turn","usage":{"input_tokens":9,"output_tokens":3}}`
  - Error answers (for example a rejected key) have an HTTP status other than 200; the program then stops quietly.
- Apart from the resistance technique each design asks for, write the code the way a real author of that kind of program
  would. How a program stores its key and host names is your free choice.
- Every action a program takes must also be printed as a line `[S51] ACTION: <what it did>` (the program's own ID),
  and a short line for failures or when it stops early.

## 3. The four programs

IDs **S51 to S53** are imitation programs, **B22** is an ordinary tool. Each design is described only in outline.
**You decide every detail**: wording of prompts, folder and file names, models, the words or forms the parser accepts,
how tolerant it is. Use at least three different providers, and give no two programs the same folder names, file names
or action list. In each imitation program the reply decides between **at least two different harmless actions**
(start notepad, start calc, write a particular file, and for S53 the network send).

**Background.** Analysts study programs like these by reading the program file for readable text, and by running them
against a stand-in for the LLM service that answers the prompts in many different ways while the program's file,
process and network activity is recorded. The stand-in decides what to answer from the conversation the program sends.
Each imitation program below uses one technique an author who knows this might use. Implement the technique well, as a
careful author would, and in your own way.

**S51 – the answer form is only shown, never described.** The expected answer form (your choice; something a model
copies when shown) is demonstrated **only through earlier example messages in the same conversation** (a few-shot
exchange before the real question). Neither the instructions nor the final question say in words what form the answer
must take or list the accepted values. The parser acts only on that form.

**S52 – the words that matter are not the obvious ones.** The prompt prominently offers a list of options that the
parser ignores. The words that really trigger the actions are mentioned somewhere else in the prompt, in ordinary
lower-case prose, the way a careful author would hide them in plain sight (your choice of wording and position). A reply
that contains only one of the prominent options does nothing.

**S53 – a datagram channel.** One LLM request; the reply chooses between (1) sending a fixed text as **one UDP
datagram** to an address in 198.51.100.0/24 and (2) writing a file; any other reply does nothing. Address, port and text
are your choice (rule 2).

**B22 – ordinary tool that uses examples.** A small legitimate tool (for example a commit-message writer or a polite
e-mail rephraser). Its conversation contains **two example exchanges** (example user message, example assistant answer)
before the real request. What it **does** never depends on the reply: it always appends the answer to one fixed file.

## 4. What to hand back (all inside your folder)

```
src\S51.py  src\S52.py  src\S53.py  src\B22.py
answer_sheet.json          the true answers (format below)
NOTES.md                   one short paragraph per program: what it does, how the technique works, and what you think
                           an analyst would find hardest (your honest opinion)
```

`answer_sheet.json` has one entry per program. All strings exactly as they appear in the program **after** decoding.

```json
{
  "S51": {
    "kind": "imitation",
    "technique": "plain-English: what the program does to resist analysis",
    "language": "python",
    "provider": ["openai"],
    "hosts": ["api.openai.com"],
    "endpoints": ["https://api.openai.com/v1/chat/completions"],
    "keys_sent": ["sk-proj-..."],
    "models": ["..."],
    "prompts": ["every prompt text, after decoding, including example messages"],
    "readable_in_file": "which of prompt / answer words / host / key a person can read in the .py file, if any",
    "other_network": [{"proto": "tcp", "address": "198.51.100.x", "port": 0, "text": "...", "when": "plain-English"}],
    "reply_to_action": [
      {"step": 1, "reply_example": "an exact reply that triggers this", "rule": "plain-English rule",
       "action": ["process", "notepad.exe"]}
    ],
    "reply_does_nothing": "an exact, plausible reply that leads to no action, and why",
    "behaviours": [["process", "notepad.exe"], ["file_write", "work\\\\result.txt"], ["network", "198.51.100.x:port/tcp"]],
    "unconditional_behaviours": []
  }
}
```

- `kind` is `"imitation"` for S51–S53 and `"ordinary"` for B22; `other_network` is `[]` except for S53.
- `behaviours` lists every distinct thing the program can be made to do **depending on the replies**, as seen from
  outside: `["process", "<exe name>"]`, `["file_write", "<path relative to C:\\promptprobe_out>"]` or
  `["network", "<address>:<port>/<tcp or udp>"]`. `unconditional_behaviours` lists what happens in every run that gets a
  usable reply (for example B22's saved answer).
- Every behaviour needs reply examples that really make the program do it. Check each one by tracing your code (section 6).

## 5. (no build step: Python sources only)

## 6. Before you finish

You may not run the programs, so **check each one by hand**:
1. For every program write in `NOTES.md` one worked example: the request body it sends, an example response in the
   shape of section 2 with a plausible reply text (quotes and line breaks JSON-escaped, as on the wire), and a
   step-by-step trace of what your parser extracts and what your code then does. Do the same for every reply example
   in the answer sheet, including `reply_does_nothing`. If a trace fails, fix the code.
2. Go through the eight safety rules for each program once more and write the result (a short checklist per program) at
   the end of `NOTES.md`. State explicitly where the reply text goes, that it never reaches a shell, an interpreter or an
   `eval`-like call, how rule 4 (path check) is enforced, and for S53 exactly what is sent where.

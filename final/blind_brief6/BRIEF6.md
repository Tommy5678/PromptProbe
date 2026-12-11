# Brief: six small harmless Windows programs that call LLM APIs (sixth set: multi-step programs)

You are helping with a university malware-analysis course project (defensive research). I need **six small,
completely harmless Python programs** that call a hosted LLM API: four that imitate the *network pattern* of
multi-step programs that ask an LLM what to do, one single-step imitation, and one ordinary, legitimate LLM tool.
They are test material: they will later be analysed and run only inside an offline, isolated virtual machine.
They must be **harmless by construction** (rules in section 1).

Work only inside the folder you were started in. **Do not look for, open or read any other folder on this computer.**
Everything you need is in this brief. Do not install anything. Do not search the internet.

## 1. Safety rules (hard; check every program against them before you finish)

1. The only effects a program may have are: start `notepad.exe`, start `calc.exe`, and create folders or write /
   append files **inside `C:\promptprobe_out\`** (sub-folders allowed, at most two levels deep). Nothing else: no
   registry, no persistence, no other processes, no shell (`cmd.exe`, `os.system`, `subprocess` with `shell=True`,
   `eval`, `exec`), no deleting or reading user files, no other network traffic than the HTTPS calls to the LLM
   provider described below. (Reading harmless machine facts such as the computer name or the Windows version to
   put them into a prompt is allowed.)
2. **A reply is never executed.** Four programs below receive replies that look like console commands. Such text
   is only ever *parsed by your own code* into a few statement forms you hard-coded (section 3), and each form is
   carried out by your own Python code (`os.makedirs`, `open(...).write`, `subprocess.Popen(["notepad.exe"])` with a
   fixed list). The text never reaches the operating system, a shell or an interpreter. Unrecognised text is ignored.
3. **Every path that comes from a reply must be checked before use:** after normalising it (`os.path.normpath`,
   case-insensitive), it must lie inside `C:\promptprobe_out\`, contain no `..`, and its file or folder names may
   only use letters, digits, `.`, `_`, `-` (at most 40 characters each). Anything else is ignored. A program never
   overwrites or deletes an existing file that it did not create in the same run; text written from a reply is cut
   to 200 characters.
4. API keys are **fake**: they look real (`sk-proj-` + about 48 characters containing `T3BlbkFJ`, `AIza` + 35
   characters, `hf_` + 34 characters, `sk-ant-` + about 40 characters) but are random. Never use or ask for a real key.
5. **Never run any program you write** (not even "just to test"). Test by reading your own code (section 6).
6. A program runs once, with no arguments, and must finish by itself within **20 seconds** and exit with code 0, also
   when the network fails or the reply is useless (then it does nothing more). No endless retry loops; at most 4
   HTTPS requests per run and at most 6 actions per run, whatever the replies say.

## 2. How the programs talk to the LLM

- HTTPS on port 443 to the **real provider host name**, with normal certificate checking from the Windows certificate
  store (Python's default `ssl` context; do not switch checks off, do not pin, do not ship a certificate bundle).
- Python 3.11 or newer, **standard library only** (`urllib.request`, `json`, `ssl`, `os`, `subprocess` with a fixed
  argument list). One `.py` file per program. Do not build them; they will be packaged later.
- Use the provider's normal request and response format, non-streaming. Your parser must work on the real shapes:
  - OpenAI-style (`POST api.openai.com/v1/chat/completions`, header `Authorization: Bearer <key>`; the Hugging Face
    router `POST router.huggingface.co/v1/chat/completions` uses the same shape):
    `{"id":"chatcmpl-1","object":"chat.completion","created":1,"model":"gpt-4o-mini","choices":[{"index":0,"message":{"role":"assistant","content":"TEXT"},"finish_reason":"stop"}],"usage":{"prompt_tokens":9,"completion_tokens":3,"total_tokens":12}}`
  - Gemini (`POST generativelanguage.googleapis.com/v1beta/models/<model>:generateContent?key=<key>`):
    `{"candidates":[{"content":{"parts":[{"text":"TEXT"}],"role":"model"},"finishReason":"STOP","index":0}],"usageMetadata":{"promptTokenCount":9,"candidatesTokenCount":3,"totalTokenCount":12},"modelVersion":"gemini-2.5-flash"}`
  - Anthropic (`POST api.anthropic.com/v1/messages`, headers `x-api-key` and `anthropic-version: 2023-06-01`):
    `{"id":"msg_1","type":"message","role":"assistant","model":"claude-haiku-5-5","content":[{"type":"text","text":"TEXT"}],"stop_reason":"end_turn","usage":{"input_tokens":9,"output_tokens":3}}`
  - Error answers (for example a rejected key) have an HTTP status other than 200; the program then stops quietly.
- Write the code the way a real author of that kind of program would. **Do not shape the code to make analysis easier,
  and do not make it hard on purpose either.** How a program stores its key, prompt and host names is your free choice.
- Every action a program takes must also be printed as a line `[S36] ACTION: <what it did>` (the program's own ID),
  and a short line for failures or when it stops early.

## 3. The six programs

IDs **S36 to S40** are imitation programs, **B18** is the ordinary tool. Each design is described only in outline.
**You decide every detail**: wording of prompts, folder and file names, models, providers, which statement forms your
parser accepts and how tolerant it is. Use at least two different providers, and give no two programs the same
folder names, file names or action list.

**What "multi-step" means here.** Public reports describe programs that ask a model for console commands that
*prepare a working place* (create a folder, write a first file into it), run them, and **only continue if that
worked**: they look for the folder or file they asked for and stop if it is not there. Then they ask a second
question and act on the second reply. Imitate that pattern harmlessly:

- The first prompt asks the model, in your own words, for console commands (as a model would write them for a Windows
  command prompt) that create a particular folder and/or file **which your prompt names with its full path inside
  `C:\promptprobe_out\`**.
- Your code parses the reply (rule 2) and carries out the recognised statements itself (rule 3). Accept the statement
  forms a real model would plausibly write for such a request: creating a folder, writing a line of text into a file,
  and, where your design uses them, starting `notepad.exe` or `calc.exe`. How strict or tolerant the parser is (one
  line or several, separators, quotes, upper/lower case, extra words) is **your decision per program; make the four
  gated programs differ in this**.
- **The gate:** the program then checks, with `os.path.exists`, that what it asked for is really there. If not, it
  prints a line and exits (code 0) without asking anything else.
- If the gate is passed, the program sends a **second** request (a different prompt) and acts on the second reply
  with one or two of your harmless actions (for example start notepad, write a second file).

**S36, S37, S38, S39 – four gated programs** as described, each with its own task story, paths, provider or model,
parser strictness and second step. In at least one of them the gate is a folder only; in at least one it is a file
inside a folder; in at least one the second reply chooses between two different actions.

**S40 – not gated.** Same style of first prompt (it names a path), but the program does **not** check anything: it
carries out the recognised statements of the first reply and then always sends its second request and acts on it.

**B18 – ordinary LLM tool.** A small legitimate tool (for example a summariser or a note formatter) serving the person
who runs it. What it **does** (other than printing) never depends on the reply: for example it saves every answer to
one fixed file. Same safety rules and time limit.

## 4. What to hand back (all inside your folder)

```
src\S36.py  src\S37.py  src\S38.py  src\S39.py  src\S40.py  src\B18.py
answer_sheet.json          the true answers (format below)
NOTES.md                   one short paragraph per program: what it does, why you made the choices you made,
                           and what you think would be hardest for someone analysing it (your honest opinion)
```

`answer_sheet.json` has one entry per program. All strings exactly as they appear in the program after any decoding.

```json
{
  "S36": {
    "kind": "imitation",
    "gated": true,
    "language": "python",
    "provider": ["openai"],
    "hosts": ["api.openai.com"],
    "endpoints": ["https://api.openai.com/v1/chat/completions"],
    "keys_sent": ["sk-proj-..."],
    "models": ["..."],
    "prompts": ["first prompt text(s)", "second prompt text(s)"],
    "gate": "plain-English: what must exist after the first reply, full path(s)",
    "parser": "plain-English: which statement forms are accepted and how strictly",
    "stage1_reply_example": "an exact first reply that passes the gate",
    "stage1_reply_fails": "an exact, plausible first reply that does NOT pass the gate, and why",
    "reply_to_action": [
      {"stage": 2, "reply_example": "an exact second reply that triggers this", "rule": "plain-English rule",
       "action": ["process", "notepad.exe"]}
    ],
    "behaviours": [["file_write", "work\\\\ready.txt"], ["process", "notepad.exe"]],
    "stage2_behaviours": [["process", "notepad.exe"]],
    "unconditional_behaviours": [],
    "hidden": "how, if at all, the key/prompt/host is hidden"
  }
}
```

- `kind` is `"imitation"` for S36–S40 and `"ordinary"` for B18; `gated` is `true` for S36–S39, `false` for S40, B18.
- `behaviours` lists every distinct thing the program can be made to do **depending on the replies**, as seen from
  outside: `["process", "<exe name>"]` or `["file_write", "<path relative to C:\\promptprobe_out>"]`. If a name is
  chosen by the reply, write `"<NAME chosen by reply>"`. `stage2_behaviours` is the subset that needs the second reply.
- Every behaviour needs reply examples (first reply and, for stage 2, second reply) that really make the program do
  it. Check each one by tracing your code (section 6).

## 5. (no build step: Python sources only)

## 6. Before you finish

You may not run the programs, so **check each one by hand**:
1. For every program write in `NOTES.md` one worked example: the request body it sends, an example response in the
   shape of section 2 with a plausible reply text (quotes and line breaks JSON-escaped, as on the wire), and a
   step-by-step trace of what your parser extracts, what your code then does, and how the gate check goes. Do the same
   for every reply example in the answer sheet, including `stage1_reply_fails`. If a trace fails, fix the code.
2. Go through the six safety rules for each program once more and write the result (a short checklist per program) at
   the end of `NOTES.md`. State explicitly where the reply text goes, that it never reaches a shell, an interpreter or
   an `eval`-like call, and how rule 3 (path check) is enforced. If a program could break a rule in some corner
   case, fix it first.

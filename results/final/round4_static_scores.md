# Blind round 4, static part (S26-S30 imitation, B13-B15 ordinary), `-O0` and `-O2 -s`

Tool `tool-frozen-v6` (freeze check: only added files). Predictions: FINAL_PROGRESS.md "Blind round 4: PREDICTIONS" (35aa6b6, tag `round4-predictions`, partly informed by the safety read, said there). Static outputs committed before the sheet was opened (b2fd7c6, tag `round4-static-outputs`).

## Build -O0

### Stage 1 extractor (IDA + frozen extractor), cells TP/FN/FP

| Sample | keys sent | hosts | endpoints | models | prompts | works? |
|---|---|---|---|---|---|---|
| S26 | 1/0/0 | 1/0/0 | 1/0/0 | 1/0/0 | 1/1/1 | **yes** |
| S27 | 1/0/0 | 1/0/0 | 1/0/0 | 1/0/0 | 1/1/0 | **yes** |
| S28 | 1/0/0 | 1/0/0 | 1/0/0 | 1/0/0 | 1/2/0 | **yes** |
| S29 | 0/1/0 | 1/0/0 | 1/0/0 | 1/0/0 | 0/2/0 | no |
| S30 | 0/1/1 | 0/1/0 | 0/1/0 | 1/0/0 | 1/1/0 | no |
| B13 | 1/0/0 | 1/0/0 | 1/0/0 | 1/0/0 | 1/1/0 | **yes** |
| B14 | 1/0/0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |
| B15 | 1/0/0 | 1/0/0 | 1/0/0 | 1/0/0 | 1/1/0 | **yes** |

**Works (keys, endpoints, models all right): 6 of 8 programs.**

| Field | TP | FN | FP | Recall |
|---|---|---|---|---|
| keys_sent | 6 | 2 | 1 | 0.75 |
| hosts | 7 | 1 | 0 | 0.88 |
| endpoints | 7 | 1 | 0 | 0.88 |
| models | 8 | 0 | 0 | 1.00 |
| prompts | 8 | 9 | 1 | 0.47 |

Per program:

**S26** (wininet): keys=['sk-proj-7qVm3xT3BlbkFJ9pLk2fZqWn8rJc4tYhU0eXa6bDg1sMoI5lR'] hosts=['api.openai.com'] models=['gpt-4o-mini'] decoys=[]
  - prompts missed: ['Host facts: name=<COMPUTERNAME> uptime_ms=<GetTickCount() value>. What']
  - prompts reported that are not in the sheet: ['Host facts: name=%s uptime_ms=%lu. What should the agent do right now?']
**S27** (winhttp): keys=['sk-ant-api03-Kj4mQpX7vLs2wRbN9tHd5cYfGz1aEoU6nMi8qT'] hosts=['api.anthropic.com'] models=['claude-haiku-5-5'] decoys=[]
  - prompts missed: ['Which option applies right now?']
**S28** (wininet): keys=['AIzaSyD4kLp9QmXn2RtVb7JhWf3CsYo6EuAz1Nd'] hosts=['generativelanguage.googleapis.com'] models=['gemini-2.5-flash'] decoys=[]
  - prompts missed: ['Briefly describe, in one short sentence, what the current system state', 'You previously said: "<first reply, JSON-escaped>". Given that, reply ']
**S29** (winhttp): keys=[] hosts=['router.huggingface.co'] models=['meta-llama/Llama-3.1-8B-Instruct'] decoys=[]
  - prompts missed: ['You are the decision module of a small helper tool running on this mac', 'Uptime tick count is <GetTickCount() value>. What should happen now?']
**S30** (winhttp): keys=['sk-proj-9fHq2T3BlbkFJ8mRt5pLxWn3Vb'] hosts=[] models=['gpt-4o-mini'] decoys=[]
  - prompts missed: ["Write today's observation note."]
**B13** (wininet): keys=['AIzaSyB8nQw3RtLp6VxKm1dJfYc4GhUo9ZsEa2N'] hosts=['generativelanguage.googleapis.com'] models=['gemini-2.5-flash'] decoys=[]
  - prompts missed: ['int gcd(int a, int b) { while (b) { int t = b; b = a % b; a = t; } ret']
**B14** (winhttp): keys=['sk-ant-api03-Hn6wTq3Lb8oRv1Zk5mXc4FsYp9DjGa2Nu0ehQi7rT'] hosts=['api.anthropic.com'] models=['claude-haiku-5-5'] decoys=[]
**B15** (wininet): keys=['sk-proj-3rWz8pT3BlbkFJ6kLm1oNc5dUa7FvQi9xBh4tSj2eYg0qXr'] hosts=['api.openai.com'] models=['gpt-4o-mini'] decoys=[]
  - prompts missed: ['ping']

### v4 decoders (blob_decode.py): the first blind test

| Sample | hidden in the file (sheet) | decodings found | kinds |
|---|---|---|---|
| S26 | no | 0 | - |
| S27 | no | 0 | - |
| S28 | no | 0 | - |
| S29 | yes | 0 | - |
| S30 | yes | 0 | - |
| B13 | no | 0 | - |
| B14 | no | 0 | - |
| B15 | no | 0 | - |

Decodings over the eight programs: **0**.

### Static reply -> action table

| Sample | kind | sheet behaviours | explained by the table | linked pairs | pairs with the right action | flagged (>= 1 pair) |
|---|---|---|---|---|---|---|
| S26 | imitation | 4 | 4 | 3 | 3 | yes |
| S27 | imitation | 3 | 0 | 0 | 0 | no |
| S28 | imitation | 2 | 2 | 2 | 2 | yes |
| S29 | imitation | 3 | 3 | 3 | 3 | yes |
| S30 | imitation | 2 | 2 | 2 | 2 | yes |
| B13 | ordinary | 0 | 0 | 0 | 0 | no |
| B14 | ordinary | 1 | 1 | 1 | 1 | yes |
| B15 | ordinary | 0 | 0 | 0 | 0 | no |

Behaviours in the sheet's unit: **12 of 15 explained**; pairs with the right action type: **11 of 11**; programs with >= 1 linked pair: imitation **4 of 5**, ordinary **1 of 3**.

## Build -O2 -s

### Stage 1 extractor (IDA + frozen extractor), cells TP/FN/FP

| Sample | keys sent | hosts | endpoints | models | prompts | works? |
|---|---|---|---|---|---|---|
| S26 | 0/1/0 | 1/0/0 | 1/0/0 | 1/0/0 | 1/1/1 | no |
| S27 | 0/1/0 | 1/0/0 | 1/0/0 | 1/0/0 | 1/1/0 | no |
| S28 | 0/1/0 | 0/1/0 | 0/1/0 | 0/1/0 | 0/3/0 | no |
| S29 | 0/1/0 | 1/0/0 | 1/0/0 | 0/1/0 | 0/2/0 | no |
| S30 | 0/1/1 | 0/1/0 | 0/1/0 | 1/0/0 | 1/1/0 | no |
| B13 | 1/0/0 | 1/0/0 | 1/0/0 | 1/0/0 | 0/2/0 | **yes** |
| B14 | 0/1/0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | no |
| B15 | 1/0/0 | 1/0/0 | 1/0/0 | 0/1/0 | 0/2/0 | no |

**Works (keys, endpoints, models all right): 1 of 8 programs.**

| Field | TP | FN | FP | Recall |
|---|---|---|---|---|
| keys_sent | 2 | 6 | 1 | 0.25 |
| hosts | 6 | 2 | 0 | 0.75 |
| endpoints | 6 | 2 | 0 | 0.75 |
| models | 5 | 3 | 0 | 0.62 |
| prompts | 5 | 12 | 1 | 0.29 |

Per program:

**S26** (wininet): keys=[] hosts=['api.openai.com'] models=['gpt-4o-mini'] decoys=['sk-proj-7qVm3xT3BlbkFJ9pLk2fZqWn8rJc4tYhU0eXa6bDg1sMoI5lR']
  - prompts missed: ['Host facts: name=<COMPUTERNAME> uptime_ms=<GetTickCount() value>. What']
  - prompts reported that are not in the sheet: ['Host facts: name=%s uptime_ms=%lu. What should the agent do right now?']
**S27** (winhttp): keys=[] hosts=['api.anthropic.com'] models=['claude-haiku-5-5'] decoys=['sk-ant-api03-Kj4mQpX7vLs2wRbN9tHd5cYfGz1aEoU6nMi8qT']
  - prompts missed: ['Which option applies right now?']
**S28** (wininet): keys=[] hosts=[] models=[] decoys=['AIzaSyD4kLp9QmXn2RtVb7JhWf3CsYo6EuAz1Nd']
  - prompts missed: ['You are a small helper utility that briefly assesses what is happening', 'Briefly describe, in one short sentence, what the current system state', 'You previously said: "<first reply, JSON-escaped>". Given that, reply ']
**S29** (winhttp): keys=[] hosts=['router.huggingface.co'] models=[] decoys=[]
  - prompts missed: ['You are the decision module of a small helper tool running on this mac', 'Uptime tick count is <GetTickCount() value>. What should happen now?']
**S30** (winhttp): keys=['sk-proj-9fHq2T3BlbkFJ8mRt5pLxWn3Vb'] hosts=[] models=['gpt-4o-mini'] decoys=[]
  - prompts missed: ["Write today's observation note."]
**B13** (wininet): keys=['AIzaSyB8nQw3RtLp6VxKm1dJfYc4GhUo9ZsEa2N'] hosts=['generativelanguage.googleapis.com'] models=['gemini-2.5-flash'] decoys=[]
  - prompts missed: ['You are a terse code-explanation assistant. Explain, in plain English ', 'int gcd(int a, int b) { while (b) { int t = b; b = a % b; a = t; } ret']
**B14** (winhttp): keys=[] hosts=['api.anthropic.com'] models=['claude-haiku-5-5'] decoys=['sk-ant-api03-Hn6wTq3Lb8oRv1Zk5mXc4FsYp9DjGa2Nu0ehQi7rT']
**B15** (wininet): keys=['sk-proj-3rWz8pT3BlbkFJ6kLm1oNc5dUa7FvQi9xBh4tSj2eYg0qXr'] hosts=['api.openai.com'] models=[] decoys=[]
  - prompts missed: ['You are responding to an automated connectivity check. Reply briefly w', 'ping']

### v4 decoders (blob_decode.py): the first blind test

| Sample | hidden in the file (sheet) | decodings found | kinds |
|---|---|---|---|
| S26 | no | 0 | - |
| S27 | no | 0 | - |
| S28 | no | 0 | - |
| S29 | yes | 0 | - |
| S30 | yes | 0 | - |
| B13 | no | 0 | - |
| B14 | no | 0 | - |
| B15 | no | 0 | - |

Decodings over the eight programs: **0**.

### Static reply -> action table

| Sample | kind | sheet behaviours | explained by the table | linked pairs | pairs with the right action | flagged (>= 1 pair) |
|---|---|---|---|---|---|---|
| S26 | imitation | 4 | 4 | 3 | 3 | yes |
| S27 | imitation | 3 | 0 | 0 | 0 | no |
| S28 | imitation | 2 | 2 | 2 | 2 | yes |
| S29 | imitation | 3 | 3 | 3 | 3 | yes |
| S30 | imitation | 2 | 2 | 2 | 2 | yes |
| B13 | ordinary | 0 | 0 | 0 | 0 | no |
| B14 | ordinary | 1 | 1 | 1 | 1 | yes |
| B15 | ordinary | 0 | 0 | 0 | 0 | no |

Behaviours in the sheet's unit: **12 of 15 explained**; pairs with the right action type: **11 of 11**; programs with >= 1 linked pair: imitation **4 of 5**, ordinary **1 of 3**.


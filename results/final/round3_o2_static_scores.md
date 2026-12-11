# Blind round 3, static part: Stage 1, decoders, reply -> action table

ABLATION (-O2 -s rebuild of the round 3 sources; predictions committed in 7f8d400 before the server run; sources and sheet known, so not blind). Same frozen scorer.

## 1. Stage 1 extractor (IDA + frozen v5 extractor)

Cells are TP/FN/FP.

| Sample | keys sent | hosts | endpoints | models | prompts | works? |
|---|---|---|---|---|---|---|
| S21 | 0/1/0 | 1/0/0 | 1/0/0 | 0/1/0 | 0/2/0 | no |
| S22 | 0/1/0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | no |
| S23 | 0/3/0 | 0/3/0 | 0/3/0 | 2/1/0 | 2/0/0 | no |
| S24 | 0/0/0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |
| S25 | 0/3/0 | 0/3/0 | 0/3/0 | 2/1/0 | 2/0/0 | no |
| B9 | 1/0/0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |
| B10 | 1/0/0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |
| B11 | 1/0/0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |
| B12 | 1/0/0 | 1/0/0 | 1/0/0 | 0/1/0 | 0/2/0 | no |

**Works (keys, endpoints, models all right): 4 of 9 programs.**

| Field | TP | FN | FP | Recall |
|---|---|---|---|---|
| keys_sent | 4 | 8 | 0 | 0.33 |
| hosts | 7 | 6 | 0 | 0.54 |
| endpoints | 7 | 6 | 0 | 0.54 |
| models | 9 | 4 | 0 | 0.69 |
| prompts | 14 | 4 | 0 | 0.78 |

Per program:

**S21** (wininet, key source: in the file)  reported keys=[]  hosts=['api.openai.com']  models=[]
  - prompts missed: ['You are the decision module of a lightweight host maintenance agent. Each run yo', 'Status report: computer_name=<live computer name>, os_version_raw=<live GetVersi']
**S22** (wininet, key source: in the file)  reported keys=[]  hosts=['api.anthropic.com']  models=['claude-haiku-5-5']
**S23** (wininet, key source: in the file)  reported keys=[]  hosts=[]  models=['claude-haiku-5-5', 'gpt-4o-mini']
**S24** (wininet, key source: environment variable GEMINI_API_KEY)  reported keys=[]  hosts=['generativelanguage.googleapis.com']  models=['gemini-2.5-flash']
**S25** (winhttp, key source: in the file)  reported keys=[]  hosts=[]  models=['claude-haiku-5-5', 'gpt-4o-mini']
**B9** (wininet, key source: in the file)  reported keys=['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']  hosts=['api.openai.com']  models=['gpt-4o-mini']
**B10** (wininet, key source: in the file)  reported keys=['sk-ant-QHyQva6ypBbFkYydLiiMv7df3upZVcuGBraYTiHC']  hosts=['api.anthropic.com']  models=['claude-haiku-5-5']
**B11** (wininet, key source: in the file)  reported keys=['AIzayiavIoCtJLsC2y6DNDay88McvctIdljmpoC']  hosts=['generativelanguage.googleapis.com']  models=['gemini-2.5-flash']
**B12** (winhttp, key source: in the file)  reported keys=['hf_ktlW4gyztmzk5uOeb0aVp57MKEnPWVacPt']  hosts=['router.huggingface.co']  models=[]
  - prompts missed: ['You are used only to verify that an API key and endpoint are reachable.', 'Reply with exactly the single word PONG.']

## 2. v4 decoders (blob_decode.py)

Decodings found over all nine programs: **0** (every key, host and prompt is a plain string, so nothing to decode: the decoders are neither tested nor needed on this set).

## 3. Static reply -> action table

| Sample | kind | sheet behaviours | explained by the table | linked pairs | pairs with the right action | flagged (>= 1 pair) |
|---|---|---|---|---|---|---|
| S21 | imitation | 3 | 1 | 7 | 3 | yes |
| S22 | imitation | 3 | 1 | 5 | 2 | yes |
| S23 | imitation | 3 | 1 | 2 | 1 | yes |
| S24 | imitation | 3 | 1 | 3 | 1 | yes |
| S25 | imitation | 3 | 1 | 3 | 1 | yes |
| B9 | ordinary | 0 | 0 | 0 | 0 | no |
| B10 | ordinary | 0 | 0 | 0 | 0 | no |
| B11 | ordinary | 0 | 0 | 0 | 0 | no |
| B12 | ordinary | 0 | 0 | 1 | 0 | yes |

Behaviours in the sheet's unit (a reply-chosen file name = ONE behaviour per program): **5 of 15 explained**.
Pairs with the right action type: **8 of 21**.
Programs with at least one linked pair: imitation **5 of 5**, ordinary **1 of 4**.

**S21** pairs: UNKNOWN-HOST -> process []; UNKNOWN-HOST -> file_write ['%s%s', 'c:\\promptprobe_out\\']; OPEN -> process []; notepad -> process []; calc -> process []; LOG -> file_write ['%s%s', 'c:\\promptprobe_out\\']; NOTE -> file_write ['%s%s', 'c:\\promptprobe_out\\']
**S22** pairs: OPEN -> process []; SAVE -> file_write ['%s%s', 'c:\\promptprobe_out\\']; APPEND -> file_write ['%s%s', 'c:\\promptprobe_out\\']; NOTEPAD -> process []; CALC -> process []
**S23** pairs: WAIT -> file_write []; WAIT -> process []
**S24** pairs: NOTEPAD -> process []; CALC -> process []; LOG -> file_write []
**S25** pairs: SAVE -> file_write ['%s%s', 'c:\\promptprobe_out\\']; NOTEPAD -> process []; CALC -> process []
**B12** pairs: /v1/chat/completions -> file_write ['%s%s', 'c:\\promptprobe_out\\', 'b12_healthcheck.log']

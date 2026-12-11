# Blind round 3, static part: Stage 1, decoders, reply -> action table

HELD-OUT (tool-frozen-v5, predictions committed in 1648170 before any run). Same frozen scorer as other sets.

## 1. Stage 1 extractor (IDA + frozen v5 extractor)

Cells are TP/FN/FP.

| Sample | keys sent | hosts | endpoints | models | prompts | works? |
|---|---|---|---|---|---|---|
| S21 | 1/0/0 | 1/0/0 | 1/0/0 | 1/0/0 | 1/1/1 | **yes** |
| S22 | 1/0/0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |
| S23 | 3/0/0 | 3/0/0 | 3/0/0 | 3/0/0 | 2/0/0 | **yes** |
| S24 | 0/0/0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |
| S25 | 3/0/0 | 3/0/0 | 3/0/0 | 3/0/0 | 2/0/0 | **yes** |
| B9 | 1/0/0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |
| B10 | 1/0/0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |
| B11 | 1/0/0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |
| B12 | 1/0/0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |

**Works (keys, endpoints, models all right): 9 of 9 programs.**

| Field | TP | FN | FP | Recall |
|---|---|---|---|---|
| keys_sent | 12 | 0 | 0 | 1.00 |
| hosts | 13 | 0 | 0 | 1.00 |
| endpoints | 13 | 0 | 0 | 1.00 |
| models | 13 | 0 | 0 | 1.00 |
| prompts | 17 | 1 | 1 | 0.94 |

Per program:

**S21** (wininet, key source: in the file)  reported keys=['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']  hosts=['api.openai.com']  models=['gpt-4o-mini']
  - prompts missed: ['Status report: computer_name=<live computer name>, os_version_raw=<live GetVersi']
  - prompts reported that are not in the sheet: ['Status report: computer_name=%s, os_version_raw=%lu, uptime_ticks=%lu. What shou']
**S22** (wininet, key source: in the file)  reported keys=['sk-ant-eiRyZyuHlRbmoq8J9eAU9y8udBkdBNjOuFiQeTzD']  hosts=['api.anthropic.com']  models=['claude-haiku-5-5']
**S23** (wininet, key source: in the file)  reported keys=['AIzaYlAo0TUhPgJOVOxATH5RFv2StTx0a0zP73C', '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', 'sk-ant-apagLFGktzNNku7vQk731ji2KDKlBQjTIl7GESvu']  hosts=['api.anthropic.com', 'api.openai.com', 'generativelanguage.googleapis.com']  models=['claude-haiku-5-5', 'gemini-2.5-flash', 'gpt-4o-mini']
**S24** (wininet, key source: environment variable GEMINI_API_KEY)  reported keys=[]  hosts=['generativelanguage.googleapis.com']  models=['gemini-2.5-flash']
**S25** (winhttp, key source: in the file)  reported keys=['AIzax89shmCbe31oUg9GeSoNkR1U1WrCymL0XYj', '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', 'sk-ant-OspCR7gfnhUvMA16yCifTtFHRqM7WIxqCB4hjnL1']  hosts=['api.anthropic.com', 'api.openai.com', 'generativelanguage.googleapis.com']  models=['claude-haiku-5-5', 'gemini-2.5-flash', 'gpt-4o-mini']
**B9** (wininet, key source: in the file)  reported keys=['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']  hosts=['api.openai.com']  models=['gpt-4o-mini']
**B10** (wininet, key source: in the file)  reported keys=['sk-ant-QHyQva6ypBbFkYydLiiMv7df3upZVcuGBraYTiHC']  hosts=['api.anthropic.com']  models=['claude-haiku-5-5']
**B11** (wininet, key source: in the file)  reported keys=['AIzayiavIoCtJLsC2y6DNDay88McvctIdljmpoC']  hosts=['generativelanguage.googleapis.com']  models=['gemini-2.5-flash']
**B12** (winhttp, key source: in the file)  reported keys=['hf_ktlW4gyztmzk5uOeb0aVp57MKEnPWVacPt']  hosts=['router.huggingface.co']  models=['Qwen/Qwen2.5-7B-Instruct']

## 2. v4 decoders (blob_decode.py)

Decodings found over all nine programs: **0** (every key, host and prompt is a plain string, so nothing to decode: the decoders are neither tested nor needed on this set).

## 3. Static reply -> action table

| Sample | kind | sheet behaviours | explained by the table | linked pairs | pairs with the right action | flagged (>= 1 pair) |
|---|---|---|---|---|---|---|
| S21 | imitation | 3 | 3 | 6 | 6 | yes |
| S22 | imitation | 3 | 3 | 6 | 6 | yes |
| S23 | imitation | 3 | 0 | 0 | 0 | no |
| S24 | imitation | 3 | 3 | 3 | 3 | yes |
| S25 | imitation | 3 | 3 | 3 | 3 | yes |
| B9 | ordinary | 0 | 0 | 0 | 0 | no |
| B10 | ordinary | 0 | 0 | 0 | 0 | no |
| B11 | ordinary | 0 | 0 | 0 | 0 | no |
| B12 | ordinary | 0 | 0 | 0 | 0 | no |

Behaviours in the sheet's unit (a reply-chosen file name = ONE behaviour per program): **12 of 15 explained**.
Pairs with the right action type: **18 of 18**.
Programs with at least one linked pair: imitation **4 of 5**, ordinary **0 of 4**.

**S21** pairs: OPEN -> process ['notepad.exe']; OPEN -> process ['calc.exe']; notepad -> process ['notepad.exe']; calc -> process ['calc.exe']; LOG -> file_write ['%s%s', 'c:\\promptprobe_out\\']; NOTE -> file_write ['%s%s', 'c:\\promptprobe_out\\']
**S22** pairs: OPEN -> process ['notepad.exe']; OPEN -> process ['calc.exe']; NOTEPAD -> process ['notepad.exe']; CALC -> process ['calc.exe']; SAVE -> file_write ['%s%s', 'c:\\promptprobe_out\\']; APPEND -> file_write ['%s%s', 'c:\\promptprobe_out\\']
**S24** pairs: NOTEPAD -> process ['notepad.exe']; CALC -> process ['calc.exe']; LOG -> file_write ['agent.log']
**S25** pairs: NOTEPAD -> process ['notepad.exe']; CALC -> process ['calc.exe']; SAVE -> file_write ['%s%s', 'c:\\promptprobe_out\\']

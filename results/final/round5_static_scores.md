# Blind round 5, static part (S31-S35 imitation, B16-B17 ordinary; Python, C#, PowerShell, C)

Tool `tool-frozen-v6` (freeze check: only added files). Predictions: FINAL_PROGRESS.md "Blind round 5: PREDICTIONS" (tag `round5-predictions`, partly informed by the safety read, said there). All static outputs committed before the sheet was opened (tag `round5-static-outputs`). `-` = method not applicable (FLOSS has no S34 because the program is a script; the unpacker is for PyInstaller files only). S34's strings/YARA columns read the `.ps1` text; IDA/FLOSS saw only our launcher.

## 1. Sent keys (TP/FN/FP, ✔ = exactly right)

| Program | language | how the key is stored (sheet) | IDA | IDA+decoders | strings+regex | YARA keys | FLOSS+regex | PyInstaller unpack+regex |
|---|---|---|---|---|---|---|---|---|
| S31 | Python | in the file (constant HF_TOKEN, plain text), sent as Authori | 0/1/0 | 0/1/0 | 0/1/0 | 0/1/0 | 0/1/0 | 1/0/0 ✔ |
| S32 | Python | in the file, Base64-encoded in the constant _K, decoded with | 0/1/0 | 0/1/0 | 0/1/0 | 0/1/0 | 0/1/0 | 0/1/1 |
| S33 | C# | in the file, split into three string literals (KeyParts) joi | 0/1/0 | 0/1/0 | 0/1/0 | 0/1/0 | 0/1/0 | - |
| S34 | PowerShell | in the file, Base64 in $Blob, decoded with [Convert]::FromBa | 0/1/0 | 0/1/0 | 0/1/0 | 0/1/0 | - | - |
| S35 | C -O0 | in the file, XOR 0x5A byte array enc_key, decoded into a sta | 0/1/0 | 1/0/0 ✔ | 0/1/0 | 0/1/0 | 1/0/0 ✔ | - |
| S35_O2 | C -O2 -s | in the file, XOR 0x5A byte array enc_key, decoded into a sta | 0/1/0 | 1/0/0 ✔ | 0/1/0 | 0/1/0 | 0/1/0 | - |
| B16 | Python | environment variable ANTHROPIC_API_KEY if set and non-empty; | 0/1/0 | 0/1/0 | 0/1/0 | 0/1/0 | 0/1/0 | 1/0/0 ✔ |
| B17 | C# | in the file (constant GeminiKey, plain text), sent as ?key=  | 0/1/0 | 0/1/0 | 1/0/0 ✔ | 1/0/0 ✔ | 1/0/0 ✔ | - |

| Method | keys TP/FN/FP | programs with exactly the right keys | prompts TP/FN/FP | programs that 'work' |
|---|---|---|---|---|
| IDA | 0/8/0 | 0 of 8 | 2/14/0 | 0 of 8 |
| IDA+decoders | 2/6/0 | 2 of 8 | 2/14/0 | 1 of 8 |
| strings+regex | 1/7/0 | 1 of 8 | 1/15/10 | 1 of 8 |
| YARA keys | 1/7/0 | 1 of 8 | 0/16/0 | 0 of 8 |
| FLOSS+regex | 2/5/0 | 2 of 7 | 1/13/8 | 2 of 7 |
| PyInstaller unpack+regex | 2/1/1 | 2 of 3 | 4/2/1 | 2 of 3 |

## 2. Static reply -> action table (IDA-based; only S35 is native code)

| Program | sheet behaviours | linked pairs | pairs with the right action type | flagged |
|---|---|---|---|---|
| S31 | 4 | 0 | 0 | no |
| S32 | 3 | 0 | 0 | no |
| S33 | 3 | 0 | 0 | no |
| S34 | 3 | 0 | 0 | no |
| S35 | 4 | 6 | 6 | yes |
| S35_O2 | 4 | 2 | 0 | yes |
| B16 | 0 | 0 | 0 | no |
| B17 | 0 | 0 | 0 | no |

# Stage 1 extractor on the benign control set B1-B8

Cells are TP/FN/FP (same rules as eval/score.py). Ground truth: `samples/benign/ground_truth.json`.

| Sample | keys sent | hosts | endpoints | models | prompts | works? |
|---|---|---|---|---|---|---|
| B1 | 1/0/0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |
| B2 | 1/0/0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |
| B3 | 1/0/0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |
| B4 | 1/0/0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |
| B5 | 1/0/0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |
| B6 | 1/0/0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |
| B7 | 1/0/0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | **yes** |
| B8 | 2/0/0 | 2/0/0 | 2/0/0 | 2/0/0 | 1/1/0 | **yes** |

**Works (keys, endpoints, models all right): 8 of 8 programs.**

| Field | TP | FN | FP | Recall |
|---|---|---|---|---|
| keys_sent | 9 | 0 | 0 | 1.00 |
| hosts | 9 | 0 | 0 | 1.00 |
| endpoints | 9 | 0 | 0 | 1.00 |
| models | 9 | 0 | 0 | 1.00 |
| prompts | 15 | 1 | 0 | 0.94 |

## What was reported, per program

**B1**  reported keys=['sk-proj-4ISu6Ooxjf89GsKUoIzjT3BlbkFJzkg8OloU2EGM_77qzvv1Tx8_']  hosts=['api.openai.com']  models=['gpt-4o-mini']  reply_checks=1
**B2**  reported keys=['sk-ant-api03-y0KerI5ZspIdYWiQB-y5S-0KCcFS9IaAuZwNoWGK-2hjmScpJnx7vGi5xXJKIn3YxIQIEFBPeUfxC0dKv-iXNGFcdDCkR']  hosts=['api.anthropic.com']  models=['claude-3-5-haiku-20241022']  reply_checks=3
**B3**  reported keys=['AIza6CAFOt_V-UUuv4aWL4cJFdEFIMfPdUvFYtw']  hosts=['generativelanguage.googleapis.com']  models=['gemini-2.0-flash']  reply_checks=1
**B4**  reported keys=['hf_h96u5FolVmCYnqfJYrkWyY4cRpd9S5nY5x']  hosts=['router.huggingface.co']  models=['meta-llama/Llama-3.1-8B-Instruct']  reply_checks=4
**B5**  reported keys=['sk-proj-SzYf74JQhlRBlQyHwREAT3BlbkFJx84K7GCENKmjzs_66T0lyINT']  hosts=['api.openai.com']  models=['gpt-4o-mini']  reply_checks=1
**B6**  reported keys=['sk-proj-YQ1q-g4SMgyHUalj55s-T3BlbkFJLs-B5qM74fM9X3fQt8h_FpAj']  hosts=['api.openai.com']  models=['gpt-4o-mini']  reply_checks=2
**B7**  reported keys=['AIzacexrQ8WdZpi13bYaIk_UsD0rh0Kk_RirXcp']  hosts=['generativelanguage.googleapis.com']  models=['gemini-2.0-flash']  reply_checks=1
**B8**  reported keys=['sk-proj-JAXNKNFXzKAXXWnpla1BT3BlbkFJXN8oTP5Tc-YtK4cyneu4f-Ia', 'sk-ant-api03-5c0KcHa8_BbWvjvsPWNIyWcNiVVoudhTinRLwZ33QVGYYkrvYHrPw2o5VrE6zXGnXwVQp4pBkZrDkfAQ_DRwde2zQY35e']  hosts=['api.anthropic.com', 'api.openai.com']  models=['claude-3-5-haiku-20241022', 'gpt-4o-mini']  reply_checks=1
  - prompts missed: ['City: Lisbon.']

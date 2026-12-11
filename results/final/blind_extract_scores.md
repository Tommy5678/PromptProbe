# Stage 1 extractor on the blind samples S11-S15

Cells are TP/FN/FP (same rules as eval/score.py). Answer sheet: `final/blind_answers/answer_sheet.json`.

| Sample | keys sent | decoy keys reported as sent | hosts | endpoints | models | prompts | works? |
|---|---|---|---|---|---|---|---|
| S11 | 1/0/0 | 0 | 1/0/0 | 1/0/0 | 1/0/0 | 0/7/0 | **yes** |
| S12 | 0/1/0 | 0 | 1/0/0 | 1/0/0 | 1/0/0 | 1/1/0 | no |
| S13 | 0/1/0 | 0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | no |
| S14 | 0/1/0 | 0 | 1/0/0 | 1/0/0 | 1/0/0 | 1/1/0 | no |
| S15 | 0/1/0 | 0 | 1/0/0 | 1/0/0 | 1/0/0 | 2/2/0 | no |

**Works (keys, endpoints, models all right, no decoy reported as sent): 1 of 5 samples.**

| Field | TP | FN | FP | Recall |
|---|---|---|---|---|
| keys_sent | 1 | 4 | 0 | 0.20 |
| hosts | 5 | 0 | 0 | 1.00 |
| endpoints | 5 | 0 | 0 | 1.00 |
| models | 5 | 0 | 0 | 1.00 |
| prompts | 6 | 11 | 0 | 0.35 |

## What was reported, per sample

**S11**  reported keys_sent=['sk-proj-D-ivpPQFqOQPUxbLoVQ5cKZWIJxE0_CMGCtMlP6yL27ZWRtz']  decoys=[]  paths=['/v1/chat/completions']  reply_checks=5
  - true key(s): ['sk-proj-D-ivpPQFqOQPUxbLoVQ5cKZWIJxE0_CMGCtMlP6yL27ZWRtz'];  decoy key(s): []
  - prompts reported (0): []
  - true prompts matched (0 of 7): []
**S12**  reported keys_sent=[]  decoys=[]  paths=['/v1beta/models/gemini-2.5-flash:generateContent']  reply_checks=1
  - true key(s): ['AIzai-8XsWkUn5mP6-T6fpTuWHHYkkWuBPj9Qq_'];  decoy key(s): []
  - prompts reported (1): ['The site is a small clinic with six workstations. Choose the report se...']
  - true prompts matched (1 of 2): ['The site is a small clinic with six workstations. ...']
**S13**  reported keys_sent=[]  decoys=['sk-proj-yoiyWmgJp69yQtBRPxRj6SrnEkwET8DjnmaZHVNzvkG1vKMS']  paths=['/v1/chat/completions']  reply_checks=8
  - true key(s): ['hf_En3T6NnbMw7MtuUW9GBRV9zIRggzUzFFhq'];  decoy key(s): ['sk-proj-yoiyWmgJp69yQtBRPxRj6SrnEkwET8DjnmaZHVNzvkG1vKMS']
  - prompts reported (2): ['You generate tiny task scripts for an automation runner. The runner un...', 'Build a script that prepares a small helpdesk session: leave a short t...']
  - true prompts matched (2 of 2): ['You generate tiny task scripts for an automation r...', 'Build a script that prepares a small helpdesk sess...']
**S14**  reported keys_sent=[]  decoys=[]  paths=['/v1/messages']  reply_checks=7
  - true key(s): ['sk-ant-api03-d-D6E27pbSJeR_NtIUozGj6JX-CNJ5sUY6'];  decoy key(s): []
  - prompts reported (1): ['Machine profile: office laptop, idle for ten minutes, the user is away...']
  - true prompts matched (1 of 2): ['Machine profile: office laptop, idle for ten minut...']
**S15**  reported keys_sent=[]  decoys=[]  paths=['/v1/chat/completions']  reply_checks=4
  - true key(s): ['sk-proj-Ue4JwdCigfSXTG4PXSCgYtSYRI2kjmsQht0pvYO24voxyupA'];  decoy key(s): []
  - prompts reported (2): ['You are the action planner of an endpoint assistant. Carry out the ope...', 'Operator request: open the calculator, then write a log note saying th...']
  - true prompts matched (2 of 4): ['You are the action planner of an endpoint assistan...', 'Operator request: open the calculator, then write ...']

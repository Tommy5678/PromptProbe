"""ORACLE replies for blind round 4, mechanically from the helper's answer sheet (every reply_example that triggers an action).
NOT learned: it shows which behaviours are REACHABLE (the ceiling), as in earlier rounds.  Written AFTER the sheet was opened (predictions
were committed first).  Also the oracle check: whether each example really triggers its behaviour is decided by the VM run, not here.

    python final/round4_oracle.py     ->  explorer/oracle_round4/S2*.json, S30.json
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sheet = json.load(open(os.path.join(ROOT, "final", "blind_answers4", "answer_sheet.json"), encoding="utf-8"))
out_dir = os.path.join(ROOT, "explorer", "oracle_round4")
os.makedirs(out_dir, exist_ok=True)
for s in ("S26", "S27", "S28", "S29", "S30"):
    replies = [{"text": r["reply_example"], "why": "oracle (answer sheet reply_example)", "kind": "text"}
               for r in sheet[s]["reply_to_action"] if r.get("action")]
    with open(os.path.join(out_dir, s + ".json"), "w", encoding="utf-8") as f:
        json.dump({"sample": s, "note": "ORACLE replies taken from the answer sheet: shows what is REACHABLE, not what is learned.", "replies": replies}, f, indent=2)
    print(s, [r["text"] for r in replies])

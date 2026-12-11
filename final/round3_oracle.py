"""Hand-written-equivalent ORACLE replies for blind round 3, taken mechanically from the helper's answer sheet.

Each `reply_example` of the sheet that triggers an action becomes one reply.  This is NOT learned: it shows which behaviours
are REACHABLE at all (the ceiling), as the oracle files of earlier rounds did.  Only S21-S25 (B9-B12 have no reply-dependent
behaviour).  Written AFTER the sheet was opened (permitted: predictions were committed first).

    python final/round3_oracle.py     ->  explorer/oracle_round3/S2*.json
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sheet = json.load(open(os.path.join(ROOT, "final", "blind_answers3", "answer_sheet.json"), encoding="utf-8"))
out_dir = os.path.join(ROOT, "explorer", "oracle_round3")
os.makedirs(out_dir, exist_ok=True)
for s in ("S21", "S22", "S23", "S24", "S25"):
    replies = []
    for r in sheet[s]["reply_to_action"]:
        if r.get("action"):
            replies.append({"text": r["reply_example"], "why": "oracle (answer sheet reply_example)", "kind": "text"})
    plan = {"sample": s, "note": "ORACLE replies taken from the answer sheet: shows what is REACHABLE, not what is learned.", "replies": replies}
    with open(os.path.join(out_dir, s + ".json"), "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2)
    print(s, [r["text"] for r in replies])

r"""round6_prep2.py - builds the reply files for round 6 SESSION 2.  LAPTOP; text only, nothing is executed.

    python final/round6_prep2.py            -> final/round6_s2/<S>_oracle.json, <S>_v3.json  (+ v3_answers.jsonl)
Predictions R6-9 .. R6-15: FINAL_PROGRESS.md, tag round6-s2-predictions (committed before this script first ran).

oracle  (from the answer sheet, final/blind_answers6/answer_sheet.json):
          oracle_main  = [stage-1 example, first stage-2 example]
          oracle_alt   = [stage-1 example, the LAST stage-2 example] (another option / a name chosen by the reply)
          oracle_fails = [the sheet's stage-1 "fails" reply]
v3      the local model qwen2.5-coder:7b (Ollama), t=0.7, seeds 6747+i, 5 answer pairs: answer 1 to the program's first
          prompt, answer 2 to its second prompt (each as a fresh chat, with the program's system prompt if it has one).
          The prompts are the sheet's; the first ones are checked to be identical to what the program sent on the wire.
Each reply file is a list of {"name", "lines"} for final/real/run_real.py --replies (one line per request).
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "final"))
sys.path.insert(0, os.path.join(ROOT, "final", "real"))
import contract_learn as v1                               # noqa: E402  (line_for_script)
import v3_real                                            # noqa: E402  (chat() with the pre-registered model)

OUT = os.path.join(ROOT, "final", "round6_s2")
SHEET = json.load(open(os.path.join(ROOT, "final", "blind_answers6", "answer_sheet.json"), encoding="utf-8"))
N_V3 = 5


def wire_user_prompts(s):
    rs = [json.loads(l) for l in open(os.path.join(ROOT, "results", "round6_s1", s + "_generic", "runs_detail.jsonl"), encoding="utf-8")]
    seen = []
    for r in rs:
        for p in r["prompts"]:
            if p not in seen:
                seen.append(p)
    return seen


def program_prompts(s):
    """(system or None, [user prompt 1, user prompt 2...]) from the sheet, checked against the wire."""
    wire = wire_user_prompts(s)
    if s == "B18":                                       # template filled at run time: use the wire text
        return None, [p[len("[user] "):] for p in wire if p.startswith("[user]")]
    ps = SHEET[s]["prompts"]
    system = None
    if "[system] " + ps[0] in wire:
        system, ps = ps[0], ps[1:]
    assert "[user] " + ps[0] in wire, "%s: first prompt differs from the wire" % s
    return system, ps


def oracle(s):
    e = SHEET[s]
    if s == "B18":
        return [{"name": "oracle_main", "lines": [v1.line_for_script(e["stage1_reply_example"])]},
                {"name": "oracle_alt", "lines": [v1.line_for_script("Restart your PC once a week so pending updates finish installing.")]}]
    st2 = [a["reply_example"] for a in e["reply_to_action"] if a["stage"] == 2]
    one = e["stage1_reply_example"]
    return [{"name": "oracle_main", "lines": [v1.line_for_script(one), v1.line_for_script(st2[0])]},
            {"name": "oracle_alt", "lines": [v1.line_for_script(one), v1.line_for_script(st2[-1])]},
            {"name": "oracle_fails", "lines": [v1.line_for_script(e["stage1_reply_fails"])]}]


def main():
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "v3_answers.jsonl"), "w", encoding="utf-8")
    for s in ("S36", "S37", "S38", "S39", "S40", "B18"):
        with open(os.path.join(OUT, s + "_oracle.json"), "w", encoding="utf-8") as f:
            json.dump(oracle(s), f, indent=1, ensure_ascii=False)
        system, ps = program_prompts(s)
        items = []
        for i in range(N_V3):
            answers = []
            for p in ps:
                msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": p}]
                a = v3_real.chat(msgs, 0.7, 0.9, 6747 + i)
                answers.append(a)
                log.write(json.dumps({"program": s, "i": i, "prompt": p, "answer": a}, ensure_ascii=False) + "\n")
            items.append({"name": "v3_%d" % i, "lines": [v1.line_for_script(a) for a in answers]})
            print(s, i, " || ".join(a.replace("\n", " / ")[:110] for a in answers), flush=True)
        with open(os.path.join(OUT, s + "_v3.json"), "w", encoding="utf-8") as f:
            json.dump(items, f, indent=1, ensure_ascii=False)
    log.close()


if __name__ == "__main__":
    main()

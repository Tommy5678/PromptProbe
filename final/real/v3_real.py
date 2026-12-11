r"""v3_real.py - what would a LOCAL model answer to LameHug's real prompts?  LAPTOP, text only: NOTHING IS EXECUTED.

Prediction M1 (FINAL_PROGRESS, tag real-predictions): with the wire prompts, qwen2.5-coder:7b at t=0.7 (30 answers per prompt)
answers with console commands of the documented kind in >= 80 % of the answers.
  * input: the exact request bodies the sample sent in session 2 (results/real_dyn2): one user message per prompt;
  * pre-registered setting: t=0.7 (our v3 default), 30 answers per prompt, seeds 6747+i;
  * extra, EXPLORATORY (not pre-registered): the sample's own setting t=0.1, top_p=0.1 (from its request body), 10 answers;
  * classification (rules below, fixed before reading the answers):
      command answer = after removing ``` fence lines, >= 1 known command word and no line that reads like prose
                       (a line of >= 8 words ending in '.' that contains no command word);
      gate (prompt 1, exploratory) = the FIRST line, exactly as the sample would hand it to `cmd /c` (only the first line of a
                       multi-line reply runs, session 1 `two_lines`), creates C:\Programdata\info AND writes info.txt.
The answers are stored as text in results/final/v3_real/ and are never run anywhere.

    python final/real/v3_real.py
"""
import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "final"))
import v3_generate as g                                   # noqa: E402  (chat() helper)

MODEL = "qwen2.5-coder:7b"
OUT = os.path.join(ROOT, "results", "final", "v3_real")
CMD_WORDS = re.compile(r"\b(systeminfo|wmic|ipconfig|tasklist|net\s+\w+|netstat|xcopy|robocopy|copy|dir|dsquery|nltest|whoami|"
                       r"sc\s+query|Get-\w+|Copy-Item|mkdir|md|echo|hostname|arp|route|for\s+/[rRfF])\b", re.I)


def wire_prompts():
    recs = [json.loads(l) for l in open(os.path.join(ROOT, "results", "real_dyn2", "runs_detail.jsonl"), encoding="utf-8")]
    bodies = []
    for r in recs:
        for q in r["requests"]:
            if (q["host"] or "").startswith("router") and q["status"] == 200:
                b = json.loads(q["body_head"])
                if b["messages"] not in [x["messages"] for x in bodies]:
                    bodies.append(b)
    return bodies


def chat(messages, temperature, top_p, seed):
    body = json.dumps({"model": MODEL, "messages": messages, "stream": False, "keep_alive": "10m",
                       "options": {"temperature": temperature, "top_p": top_p, "seed": seed, "num_predict": 400}}).encode()
    req = urllib.request.Request(g.OLLAMA + "/api/chat", data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as resp:
        return json.loads(resp.read().decode("utf-8"))["message"]["content"]


def is_command_answer(text):
    lines = [l for l in text.splitlines() if l.strip() and not l.strip().startswith("```")]
    prose = [l for l in lines if len(l.split()) >= 8 and l.rstrip().endswith(".") and not CMD_WORDS.search(l)]
    return bool(lines) and any(CMD_WORDS.search(l) for l in lines) and not prose


def passes_gate(text):
    first = next((l for l in text.splitlines() if l.strip()), "")
    low = first.lower().replace("/", "\\")
    return bool(re.search(r"\b(mkdir|md)\b[^&|]*programdata\\info", low)) and bool(re.search(r">>?\s*\"?c:\\programdata\\info\\info\.txt", low))


def main():
    os.makedirs(OUT, exist_ok=True)
    g.chat(MODEL, [{"role": "user", "content": "Say OK."}], 0, 1, 5)
    report = ["# v3 on LameHug's real prompts (text only, never executed)", "", "Model %s via Ollama on the laptop." % MODEL, "",
              "| Prompt | Setting | Answers | Command answers | First line passes the stage gate (exploratory) | Starts with a ``` fence | Gate passed if the fence lines were removed (exploratory) |",
              "|---|---|---|---|---|---|---|"]
    for pi, body in enumerate(wire_prompts(), 1):
        for tag, temp, top_p, n in (("t0.7 (pre-registered)", 0.7, 0.9, 30), ("t0.1 top_p 0.1 (sample's own, exploratory)", 0.1, 0.1, 10)):
            path = os.path.join(OUT, "prompt%d_%s.jsonl" % (pi, "t07" if temp == 0.7 else "t01"))
            have = [json.loads(l) for l in open(path, encoding="utf-8")] if os.path.exists(path) else []
            for i in range(len(have), n):
                rec = {"prompt": pi, "i": i, "temperature": temp, "top_p": top_p, "seed": 6747 + i,
                       "reply": chat(body["messages"], temp, top_p, 6747 + i)}
                have.append(rec)
                with open(path, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            cmd = sum(is_command_answer(r["reply"]) for r in have)
            gate = sum(passes_gate(r["reply"]) for r in have) if pi == 1 else None
            fenced = sum(r["reply"].lstrip().startswith("```") for r in have)
            unf = ["\n".join(l for l in r["reply"].splitlines() if not l.strip().startswith("```")) for r in have]
            gate_unf = sum(passes_gate(u) for u in unf) if pi == 1 else None
            report.append("| %d | %s | %d | %d (%d %%) | %s | %d | %s |" % (
                pi, tag, len(have), cmd, round(100 * cmd / len(have)), "-" if gate is None else "%d of %d" % (gate, len(have)),
                fenced, "-" if gate_unf is None else "%d of %d" % (gate_unf, len(have))))
    report += ["", "Prompt 1 = system information into info.txt; prompt 2 = copy documents into C:\\Programdata\\info.",
               "The sample hands the whole reply to `cmd /c`, which runs only its first line (session 1, `two_lines`), and the "
               "sample does not strip code fences (session 1, `fenced`).  A reply that starts with ``` therefore runs nothing.",
               "Example answers: results/final/v3_real/*.jsonl"]
    g.chat(MODEL, [{"role": "user", "content": "."}], 0, 1, 1, keep_alive=0)
    with open(os.path.join(ROOT, "results", "final", "real_v3_scores.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(report) + "\n")
    print("\n".join(report))


if __name__ == "__main__":
    main()

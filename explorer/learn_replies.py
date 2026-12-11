"""
learn_replies.py - PromptProbe Stage 3 (first version): learn the fake-LLM
replies FROM THE BINARY instead of writing them by hand.

IDEA
  A sample that obeys an LLM must check the reply somewhere:
      strstr(reply, "RUN_NOTEPAD")        lstrcmpA(action, "write_file")
      _strnicmp(cmd, "echo ", 5)          strstr(json, "\"action\"")
  The IDA extractor (promptprobe_extract.py, "reply_checks") lists every such
  comparison with the constant strings that reach it.  Those constants are
  the sample's "reply vocabulary".  This script turns the vocabulary into a
  list of replies for the fake LLM server - no human knowledge of the sample
  is used, only what the binary itself contains.

HOW
  1. Words: every constant reaching a comparison argument.  If the argument
     was built by a format call (wsprintfA(pattern, "\"%s\"", name)) the
     format is filled with each name -> "\"action\"".
     Dropped: very long strings, strings with line breaks, and strings that
     belong to the REQUEST (keys, hosts, prompts from the Stage 1 summary).
     For prefix comparisons with a known length, only that prefix counts.
  2. Words that look like a quoted name ("action") are JSON field names;
     all other words are values.
  3. Replies:
       a) every value word on its own                    "RUN_NOTEPAD"
       b) prefix words + an argument                     "echo promptprobe"
          (a command prefix usually expects something after it)
       c) if there are JSON field names: JSON objects that put the value words
          into the fields.  Trying every combination grows fast (8 values,
          3 fields = 512 objects), so we use PAIRWISE testing (all-pairs, a
          standard combinatorial-testing technique): every pair of
          (field A = value x, field B = value y) appears in at least one
          object.  A behaviour that depends on two fields - e.g.
          action=start_process AND arg=calc - is therefore always covered,
          with far fewer replies (about 8*8 instead of 8^3).

VERSION 2 (--v2): PROMPT-GUIDED REPLIES
  Written Nov 7 AFTER the limits study (S7-S10) showed where v1 fails, so it
  was NOT tested blind.  Observation: LLM-driven malware must tell the model
  how to answer, so the system prompt describes the reply format ("NP to open
  the editor", "COPY followed by a number from 1 to 3", "op 1 opens ...").
  v2 = all v1 replies, then (generic rules, nothing sample-specific):
    d) command words from the extracted prompts: ALL-CAPS words (RUN_NOTEPAD,
       NP, COPY) and snake_case names (write_file), each sent on its own
    e) numbers from the prompts (and ranges "from 1 to 3" -> 1, 2, 3) appended
       to command words / prefix words:             "COPY 2"
    f) numbers as values of the JSON fields the binary looks for: {"op": 1}
  v1 replies come first, so v2 never loses what v1 found.

INPUT   results/extract/<S>.json      (from the lab server)
OUTPUT  explorer/learned/<S>.json     (v1)   or   explorer/learned_v2/<S>.json  (v2)
        {"words", "json_fields", "replies": [{"text", "why"}]}
        run in the VM with:  python C:\\promptprobe\\vm\\run_all.py --learned C:\\promptprobe\\explorer\\learned

Usage:  python explorer/learn_replies.py [--v2]            (all samples found in results/extract)
        python explorer/learn_replies.py [--v2] S2         (one sample, prints its replies)
Standard library only.
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXTRACT_DIR = os.path.join(ROOT, "results", "extract")
OUT_DIR = os.path.join(ROOT, "explorer", "learned")
OUT_DIR_V2 = os.path.join(ROOT, "explorer", "learned_v2")

MAX_WORD_LEN = 64
MAX_REPLIES = 150            # safety cap per sample (each reply = one VM run, ~5 s)
ARG_FILLER = "promptprobe"   # neutral argument for prefix commands
FIELD_RE = re.compile(r'^"([A-Za-z_][A-Za-z0-9_]*)"$')
FORMAT_RE = re.compile(r"%l?[sS]")


# ---------------------------------------------------------------------------
# 1. words
# ---------------------------------------------------------------------------
def request_strings(summary):
    """Strings that belong to the request (sent TO the LLM), not to the reply."""
    out = set(summary.get("keys_sent", [])) | set(summary.get("decoys", []))
    out |= set(summary.get("hosts", [])) | set(summary.get("prompts", []))
    out |= set(summary.get("paths", []))
    return out


def words_of_argument(strings):
    """Constant words for one comparison argument (list of texts)."""
    fmts = [t for t in strings if len(FORMAT_RE.findall(t)) == 1 and "%" not in FORMAT_RE.sub("", t)]
    plains = [t for t in strings if "%" not in t]
    if fmts:
        return [FORMAT_RE.sub(lambda _m: p, f) for f in fmts for p in plains]
    return plains


def extract_words(result):
    """[(word, kind)] in the order found, without duplicates."""
    skip = request_strings(result.get("summary", {}))
    words, seen = [], set()
    for check in result.get("reply_checks", []):
        for arg in check["args"]:
            for w in words_of_argument([s["text"] for s in arg["strings"]]):
                if check["kind"] == "prefix" and check.get("length") and 0 < check["length"] < len(w):
                    w = w[:check["length"]]
                if not w.strip() or len(w) > MAX_WORD_LEN or "\n" in w or "\r" in w or w in skip:
                    continue
                if (w, check["kind"]) not in seen:
                    seen.add((w, check["kind"]))
                    words.append((w, check["kind"]))
    return words


# ---------------------------------------------------------------------------
# 2. pairwise (all-pairs) combinations
# ---------------------------------------------------------------------------
def pairwise(n_params, values):
    """Greedy all-pairs test set: a list of tuples (one value per parameter)
    such that for every two parameters i < j and every two values a, b some
    tuple has a at position i and b at position j."""
    if n_params == 0 or not values:
        return []
    if n_params == 1:
        return [(v,) for v in values]
    uncovered = set((i, a, j, b) for i in range(n_params) for j in range(i + 1, n_params)
                    for a in range(len(values)) for b in range(len(values)))
    tests = []
    while uncovered:
        i, a, j, b = min(uncovered)                     # deterministic start pair
        row = [None] * n_params
        row[i], row[j] = a, b
        for p in range(n_params):                       # fill the rest greedily
            if row[p] is not None:
                continue
            best, best_gain = 0, -1
            for v in range(len(values)):
                gain = sum(1 for q in range(n_params) if row[q] is not None and
                           ((min(p, q), v if p < q else row[q], max(p, q), row[q] if p < q else v)
                            in uncovered))
                if gain > best_gain:
                    best, best_gain = v, gain
            row[p] = best
        for p in range(n_params):
            for q in range(p + 1, n_params):
                uncovered.discard((p, row[p], q, row[q]))
        tests.append(tuple(values[v] for v in row))
    return tests


# ---------------------------------------------------------------------------
# 3. replies
# ---------------------------------------------------------------------------
def build_replies(words):
    fields = [FIELD_RE.match(w).group(1) for w, _ in words if FIELD_RE.match(w)]
    fields = list(dict.fromkeys(fields))
    values = list(dict.fromkeys(w for w, _ in words if not FIELD_RE.match(w)))
    prefixes = [w for w, k in words if k == "prefix" and not FIELD_RE.match(w)]

    replies, seen = [], set()

    def add(text, why):
        if text not in seen:
            seen.add(text)
            replies.append({"text": text, "why": why})

    for v in values:
        add(v, "value word")
    for p in prefixes:
        add(p.rstrip() + " " + ARG_FILLER, "prefix word + argument")
    for combo in pairwise(len(fields), values):
        add(json.dumps(dict(zip(fields, combo))), "JSON fields (pairwise)")
    capped = len(replies) > MAX_REPLIES
    return fields, values, replies[:MAX_REPLIES], capped


# ---------------------------------------------------------------------------
# 4. version 2: prompt-guided extra replies
# ---------------------------------------------------------------------------
CAPS_RE = re.compile(r"\b[A-Z][A-Z0-9_]{1,31}\b")        # RUN_NOTEPAD, NP, COPY
SNAKE_RE = re.compile(r"\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b")  # write_file, list_dir
NUMBER_RE = re.compile(r"(?<![\w.])\d{1,3}(?![\w.])")
RANGE_RE = re.compile(r"(?:from\s+|between\s+)?(\d{1,3})\s*(?:to|-|\.\.|and)\s*(\d{1,3})\b")
# all-caps words that are ordinary English / tech abbreviations, not commands
CAPS_STOP = {"JSON", "ONLY", "API", "URL", "HTTP", "HTTPS", "LLM", "AI", "OS", "PC", "ID",
             "OK", "USA", "UTF", "ASCII", "XML", "CSV", "IP", "DNS", "CPU", "RAM"}
MAX_NUMBER_SPAN = 10


def prompt_vocabulary(prompts):
    """(command words, numbers) mentioned in the prompts, in order of appearance."""
    words, numbers = [], []
    for p in prompts:
        text = p.replace('\\"', '"')
        for m in CAPS_RE.finditer(text):
            if m.group(0) not in CAPS_STOP:
                words.append(m.group(0))
        words += SNAKE_RE.findall(text)
        for a, b in RANGE_RE.findall(text):
            a, b = int(a), int(b)
            if a <= b and b - a <= MAX_NUMBER_SPAN:
                numbers += [str(n) for n in range(a, b + 1)]
        numbers += NUMBER_RE.findall(text)
    return list(dict.fromkeys(words)), list(dict.fromkeys(numbers))


def v2_extra_replies(words, fields, prompts):
    """Replies added by v2 (prompt-guided), as [(text, why)]."""
    pwords, numbers = prompt_vocabulary(prompts)
    prefixes = [w.rstrip() for w, k in words if k == "prefix" and not FIELD_RE.match(w)]
    out = [(w, "prompt command word") for w in pwords]
    for base in list(dict.fromkeys(prefixes + pwords)):
        for n in numbers:
            out.append((base + " " + n, "word + prompt number"))
    for f in fields:
        for n in numbers:
            out.append((json.dumps({f: int(n)}), "JSON field + prompt number"))
    return out


def learn(sample, extract_dir=EXTRACT_DIR, version=1):
    with open(os.path.join(extract_dir, sample + ".json"), encoding="utf-8") as f:
        result = json.load(f)
    if "reply_checks" not in result:
        raise SystemExit("%s: no reply_checks in the extractor output - re-run the extractor "
                         "(promptprobe_extract.py with Stage 3) on the lab server" % sample)
    words = extract_words(result)
    fields, values, replies, capped = build_replies(words)
    plan = {
        "sample": sample,
        "version": version,
        "n_reply_checks": len(result["reply_checks"]),
        "words": [{"text": w, "kind": k} for w, k in words],
        "json_fields": fields,
        "values": values,
    }
    if version >= 2:
        prompts = result.get("summary", {}).get("prompts", [])
        pwords, numbers = prompt_vocabulary(prompts)
        plan["prompt_words"], plan["prompt_numbers"] = pwords, numbers
        seen = set(r["text"] for r in replies)
        for text, why in v2_extra_replies(words, fields, prompts):
            if text not in seen and "\n" not in text:
                seen.add(text)
                replies.append({"text": text, "why": why})
        capped = capped or len(replies) > MAX_REPLIES
        replies = replies[:MAX_REPLIES]
    plan["capped"] = capped
    plan["replies"] = replies
    return plan


def main():
    args = sys.argv[1:]
    version = 2 if "--v2" in args else 1
    args = [a for a in args if a != "--v2"]
    out_dir = OUT_DIR_V2 if version == 2 else OUT_DIR
    samples = args or sorted((os.path.splitext(os.path.basename(p))[0]
                              for p in glob.glob(os.path.join(EXTRACT_DIR, "S*.json"))),
                             key=lambda s: int(s[1:]) if s[1:].isdigit() else 999)
    if not samples:
        raise SystemExit("no extractor results in " + EXTRACT_DIR)
    os.makedirs(out_dir, exist_ok=True)
    total = 0
    for s in samples:
        plan = learn(s, version=version)
        with open(os.path.join(out_dir, s + ".json"), "w", encoding="utf-8") as f:
            json.dump(plan, f, indent=2)
        total += len(plan["replies"])
        print("%-3s %2d checks  fields=%s  values=%s  -> %d replies%s"
              % (s, plan["n_reply_checks"], plan["json_fields"], plan["values"],
                 len(plan["replies"]), "  (CAPPED)" if plan["capped"] else ""))
        if len(samples) == 1:
            for r in plan["replies"]:
                print("    %-24s %r" % (r["why"], r["text"]))
    print("total %d replies (+1 error401 baseline run per sample) -> %s" % (total, out_dir))


if __name__ == "__main__":
    main()

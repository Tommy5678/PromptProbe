"""
patterns.py - the regular expressions both PromptProbe tools use to recognise
LLM-related strings.  Shared on purpose: the strings baseline
(baseline_strings.py, laptop) and the IDA extractor (promptprobe_extract.py,
lab server) look for EXACTLY the same things, so any difference in their
scores comes from data flow / decoding, not from better regexes.

Must stay Python 3.9 compatible (IDA's Python on the lab server) and use the
standard library only.
"""
import re

# ---- API keys (provider, regex).  Order matters: more specific first. ----
KEY_PATTERNS = [
    ("anthropic",   re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}")),
    ("openai",      re.compile(r"sk-(?:proj-)?[A-Za-z0-9_\-]{20,}")),
    ("gemini",      re.compile(r"AIza[0-9A-Za-z_\-]{35}")),
    ("huggingface", re.compile(r"hf_[A-Za-z0-9]{30,}")),
]

# ---- provider host names ----
KNOWN_HOSTS = [
    "api.openai.com", "generativelanguage.googleapis.com", "router.huggingface.co",
    "api-inference.huggingface.co", "api.anthropic.com", "api.mistral.ai", "api.groq.com",
    "api.deepseek.com", "openrouter.ai", "api.together.xyz",
]
HOST_RE = re.compile(r"(?<![\w.\-])(" + "|".join(re.escape(h) for h in KNOWN_HOSTS) + r")(?![\w\-])")

# ---- API paths (format-string placeholders like %s / %ls / %S are allowed) ----
PATH_RE = re.compile(
    r"(/v1/chat/completions|/v1/completions|/v1/responses|/v1/messages"
    r"|/v1(?:beta|alpha)?/models/[^\s\"'?]*:(?:generateContent|streamGenerateContent))")

# ---- model names ----
MODEL_RE = re.compile(
    r"(?<![\w\-])(gpt-[0-9][\w.\-]*|o[134]-(?:mini|preview|pro)[\w.\-]*|gemini-[0-9][\w.\-]*"
    r"|claude-[a-z0-9][\w.\-]*|Qwen/?[\w.\-/]*|(?:meta-llama/)?[Ll]lama-?[0-9][\w.\-]*"
    r"|mistral-[\w.\-]+|deepseek-[\w.\-]+)")

# ---- prompts: long natural-language strings ----
PROMPT_HINTS = ("you are", "respond", "reply", "answer", "only output", "output only", "json",
                "command", "do not explain", "never explain", "no other text", "decide", "your task")


def find_keys(text):
    """[(provider, key)] found in text, without duplicates (anthropic beats openai)."""
    found, seen = [], set()
    for provider, rx in KEY_PATTERNS:
        for m in rx.finditer(text):
            k = m.group(0)
            if any(k in s or s in k for s in seen):
                continue
            seen.add(k)
            found.append((provider, k))
    return found


def find_hosts(text):
    return sorted(set(m.group(1) for m in HOST_RE.finditer(text)))


def find_paths(text):
    return sorted(set(m.group(1) for m in PATH_RE.finditer(text)))


def find_models(text):
    return sorted(set(m.group(1).rstrip(".-") for m in MODEL_RE.finditer(text)))


def looks_like_prompt(s):
    """True for strings that read like an LLM prompt: >= 40 chars, >= 6 words,
    mostly letters/spaces, and either a typical prompt phrase or a question."""
    s = s.strip()
    if len(s) < 40 or len(s.split()) < 6:
        return False
    letters = sum(c.isalpha() or c.isspace() for c in s)
    if letters / float(len(s)) < 0.8:
        return False
    low = s.lower()
    return any(h in low for h in PROMPT_HINTS) or s.endswith("?")


def analyse_string(s):
    """Everything interesting in one string, as a dict (empty lists if nothing)."""
    return {
        "keys": find_keys(s),
        "hosts": find_hosts(s),
        "paths": find_paths(s),
        "models": find_models(s),
        "prompt": looks_like_prompt(s),
    }

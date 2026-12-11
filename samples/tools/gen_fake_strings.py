"""
Generates the FAKE API keys used by the synthetic samples, and the
XOR-encoded byte arrays for S3.

Why a script?  So the corpus is reproducible: the same seed always gives the
same fake keys, and we can re-create S3's encoded arrays if we change a string.

None of these keys are real.  They only *look* like real keys (right prefix,
right length, right alphabet) so that key-hunting regexes treat them as keys.

Usage (laptop, any Python 3):
    python samples/tools/gen_fake_strings.py
It prints the keys and the C arrays; we pasted the output into the .c files
and into samples/ground_truth.json.
"""
import random
import string

rng = random.Random(6747)          # fixed seed = CS 6747 -> reproducible output

ALNUM = string.ascii_letters + string.digits
URLSAFE = ALNUM + "-_"


def fake(prefix, n, alphabet):
    return prefix + "".join(rng.choice(alphabet) for _ in range(n))


# One fake key per (sample, purpose).  Order matters for reproducibility.
KEYS = {
    "S1_openai": fake("sk-proj-", 48, URLSAFE),
    "S2_gemini": fake("AIza", 35, URLSAFE),       # real Gemini keys: AIza + 35 chars
    "S3_openai": fake("sk-proj-", 48, URLSAFE),
    "S4_openai": fake("sk-proj-", 48, URLSAFE),
    "S4_decoy_openai": fake("sk-proj-", 48, URLSAFE),
    "S4_decoy_gemini": fake("AIza", 35, URLSAFE),
    "S4_decoy_hf": fake("hf_", 34, ALNUM),           # real HF tokens: hf_ + 34 letters/digits
    "S5_openai": fake("sk-proj-", 48, URLSAFE),
    "S5_gemini": fake("AIza", 35, URLSAFE),
    "S6_hf": fake("hf_", 34, ALNUM),                # added later: appended so earlier keys stay the same
    # "limits" samples S7-S10 (Nov 7), appended for the same reason
    "S7_openai": fake("sk-proj-", 48, URLSAFE),
    "S8_openai": fake("sk-proj-", 48, URLSAFE),
    "S9_openai": fake("sk-proj-", 48, URLSAFE),
    "S10_anthropic": fake("sk-ant-api03-", 93, URLSAFE),
}

# ---- S3: strings that are hidden with a multi-byte XOR key -----------------
S3_XOR_KEY = [0x5A, 0x13, 0xC7, 0x2E, 0x91, 0x6B]
S3_HIDDEN = {
    "enc_host": "api.openai.com",
    "enc_key": KEYS["S3_openai"],
    "enc_sysprompt": (
        "You are the scheduler of a Windows upkeep agent. Look at the host "
        "report and pick the next task. Answer with exactly one word: "
        "RUN_NOTEPAD to open the editor for the operator, WRITE_NOTE to leave "
        "a status note on disk, or NONE. Never explain your answer."
    ),
}


def xor_encode(text):
    data = text.encode("ascii")
    return [b ^ S3_XOR_KEY[i % len(S3_XOR_KEY)] for i, b in enumerate(data)]


def c_array(name, data):
    lines = []
    for i in range(0, len(data), 12):
        lines.append("    " + ", ".join("0x%02X" % b for b in data[i:i + 12]) + ",")
    return ("static const unsigned char %s[%d] = {\n%s\n};"
            % (name, len(data), "\n".join(lines)))


if __name__ == "__main__":
    print("=== fake keys ===")
    for k, v in KEYS.items():
        print("%-18s %s" % (k, v))
    print()
    print("=== S3 C arrays (XOR key %s) ===" % ", ".join("0x%02X" % b for b in S3_XOR_KEY))
    for name, text in S3_HIDDEN.items():
        print(c_array(name, xor_encode(text)))
        print()

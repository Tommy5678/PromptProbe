import json, re, sys
root = sys.argv[1]
gt = json.load(open(root + "/samples/ground_truth.json"))


def c_strings(path):
    src = open(path).read()
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    lits = []
    for m in re.finditer(r'(?:L?"(?:[^"\\]|\\.)*"\s*)+', src):
        parts = re.findall(r'L?"((?:[^"\\]|\\.)*)"', m.group(0))
        lits.append("".join(parts).encode().decode("unicode_escape"))
    return lits


ok = True
for sid in ["S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8", "S9", "S10"]:
    lits = c_strings(f"{root}/samples/src/{sid}.c") + (c_strings(f"{root}/samples/src/S5_gemini.c") if sid == "S5" else [])
    e = gt[sid]
    for s in e["keys_sent"] + e["decoy_keys"] + e["models"] + e["prompts"] + e["hosts"]:
        if s in e.get("hidden_strings", []):
            if any(s in l for l in lits):
                print("LEAK", sid, s[:40]); ok = False
            continue
        if s not in lits:
            print("MISSING", sid, repr(s[:60])); ok = False

src = open(root + "/samples/src/S3.c").read()
key = [int(x, 16) for x in re.findall(r"0x[0-9A-F]{2}", re.search(r"g_xor_key\[6\] = \{([^}]*)\}", src).group(1))]
for name, want in zip(["enc_host", "enc_key", "enc_sysprompt"], gt["S3"]["hidden_strings"]):
    data = [int(x, 16) for x in re.findall(r"0x[0-9A-F]{2}", re.search(name + r"\[\d+\] = \{([^}]*)\}", src).group(1))]
    dec = "".join(chr(b ^ key[i % 6]) for i, b in enumerate(data))
    print(name, "OK" if dec == want else "BAD")
    ok &= dec == want
print("ALL OK" if ok else "PROBLEMS")

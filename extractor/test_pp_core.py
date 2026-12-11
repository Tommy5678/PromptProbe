"""
test_pp_core.py - laptop tests for pp_core.py (the IDA-independent part of
the extractor).  Reads the compiled samples as DATA only (never runs them).

Checks:
  1. name normalisation of IDA import names
  2. format-string argument counting
  3. reading ASCII / UTF-16 C strings from bytes
  4. XOR brute force on S3's REAL encoded blobs, using the key-array bytes
     exactly as the IDA script will read them (from the address the decoder
     function references), and the immediate length argument of each call
  5. build_summary on S4-like input (decoys separated from the sent key)

Usage:  python extractor/test_pp_core.py
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import pp_core  # noqa: E402

fails = []


def check(cond, what):
    print(("  ok   " if cond else "  FAIL ") + what)
    if not cond:
        fails.append(what)


class PE(object):
    """Minimal PE reader: map a virtual address to bytes (for the test only)."""

    def __init__(self, path):
        self.data = open(path, "rb").read()
        pe = struct.unpack_from("<I", self.data, 0x3C)[0]
        nsec = struct.unpack_from("<H", self.data, pe + 6)[0]
        opt_size = struct.unpack_from("<H", self.data, pe + 20)[0]
        self.base = struct.unpack_from("<I", self.data, pe + 24 + 28)[0]
        self.secs = []
        off = pe + 24 + opt_size
        for i in range(nsec):
            name, vsize, va, rsize, raw = struct.unpack_from("<8sIIII", self.data, off + 40 * i)
            self.secs.append((name.rstrip(b"\0").decode(), self.base + va, vsize, raw, rsize))

    def read(self, va, n):
        for name, start, vsize, raw, rsize in self.secs:
            if start <= va < start + max(vsize, rsize):
                o = va - start
                return self.data[raw + o: raw + min(o + n, rsize)]
        return b""

    def find(self, needle):
        i = self.data.find(needle)
        for name, start, vsize, raw, rsize in self.secs:
            if raw <= i < raw + rsize:
                return start + (i - raw)
        return None


print("1. normalize_name")
for raw, want in [("__imp__InternetOpenA@20", "InternetOpenA"), ("_lstrcpyA@8", "lstrcpyA"),
                  ("j_wsprintfA", "wsprintfA"), ("_snprintf", "_snprintf"),
                  ("__imp_WinHttpConnect", "WinHttpConnect"), ("_strcpy", "strcpy")]:
    check(pp_core.normalize_name(raw) == want, "%s -> %s" % (raw, pp_core.normalize_name(raw)))

print("2. count_format_args")
check(pp_core.count_format_args("Authorization: Bearer %s\r\n") == 1, "Bearer %s -> 1")
check(pp_core.count_format_args("/v1beta/models/%s:generateContent?key=%s") == 2, "gemini path -> 2")
check(pp_core.count_format_args("100%% done %d %ls") == 2, "%% ignored")

print("3. read_c_string")
check(pp_core.read_c_string(b"api.openai.com\x00junk") == ("api.openai.com", "ascii"), "ascii")
check(pp_core.read_c_string("gemini-2.0-flash".encode("utf-16le") + b"\x00\x00") == ("gemini-2.0-flash", "utf16"), "utf16")
check(pp_core.read_c_string(b"\x3b\x63\xae\x00") == (None, None), "binary blob is not a string")

print("4. XOR brute force on S3's real blobs")
gt = json.load(open(os.path.join(ROOT, "samples", "ground_truth.json")))
pe = PE(os.path.join(ROOT, "samples", "bin", "S3.exe"))
key_va = pe.find(bytes([0x5A, 0x13, 0xC7, 0x2E, 0x91, 0x6B]))
check(key_va is not None, "key array found in S3.exe at 0x%x" % (key_va or 0))
# The IDA script reads up to 32 bytes at the address referenced by the decoder
# (that includes bytes of the following blob - the brute force must cope).
key_src = pe.read(key_va, 32)
for want, length in zip(gt["S3"]["hidden_strings"], [14, 56, 254]):
    enc = bytes(ord(c) ^ [0x5A, 0x13, 0xC7, 0x2E, 0x91, 0x6B][i % 6] for i, c in enumerate(want))
    blob_va = pe.find(enc)
    blob = pe.read(blob_va, 4096)
    text, key = pp_core.try_xor_decode(blob, [key_src], lengths=[length])
    check(text == want, "blob @0x%x len %d -> %r (key %s)" % (blob_va, length, (text or "")[:40],
                                                           key.hex() if key else None))
    # without the length argument (decode until non-printable)
    text2, _ = pp_core.try_xor_decode(blob, [key_src], lengths=None)
    check(text2 is not None and text2.startswith(want), "  same blob without length -> %r" % (text2 or "")[:40])

print("4b. stack string from S6's real byte stores (objdump, static only)")
import re as _re  # noqa: E402
import subprocess  # noqa: E402
objdump = r"C:\msys64\mingw32\bin\objdump.exe"
if os.path.exists(objdump):
    asm = subprocess.run([objdump, "-d", "--no-show-raw-insn", "-M", "intel",
                          os.path.join(ROOT, "samples", "bin", "S6.exe")],
                         capture_output=True, text=True).stdout
    body = asm.split("<_build_token>:")[1].split("\n\n")[0]
    # mov BYTE PTR [ebp-0x34],0x68   -> offset -0x34 : 0x68
    stores = {}
    for m in _re.finditer(r"mov\s+BYTE PTR \[ebp-0x([0-9a-f]+)\],0x([0-9a-f]+)", body):
        stores[-int(m.group(1), 16)] = int(m.group(2), 16)
    texts = [t for _, t in pp_core.all_stack_strings(stores)]
    check(gt["S6"]["keys_sent"][0] in texts, "S6 token rebuilt from %d byte stores: %s" % (len(stores), texts))
else:
    print("  (objdump not found, skipped)")

print("5. build_summary (S4-like)")
s4 = gt["S4"]
reaching = [s4["keys_sent"][0], "api.openai.com", "/v1/chat/completions", "gpt-4o"] + s4["prompts"]
summary = pp_core.build_summary(reaching, reaching + s4["decoy_keys"])
check(summary["keys_sent"] == s4["keys_sent"], "only the sent key is reported as sent")
check(sorted(summary["decoys"]) == sorted(s4["decoy_keys"]), "3 decoys recognised")
check(len(summary["prompts"]) == 2, "both prompts reported")
check(not pp_core.looks_like_sent_prompt('"},{"role":"user","content":"'), "JSON fragment is not a prompt")
check(not pp_core.looks_like_sent_prompt("Mozilla/5.0 (Windows NT 10.0; Win64; x64)"), "user agent is not a prompt")
check(pp_core.looks_like_sent_prompt("Status: user active, last note written yesterday. Vote now."),
      "S5 user prompt accepted when it reaches the body")
# first IDA run (Nov 7): the header template reached a sink and was reported as a prompt in S5 and S6
check(not pp_core.looks_like_sent_prompt("Authorization: Bearer %s\r\nContent-Type: application/json\r\n"),
      "HTTP header template is not a prompt")
check(pp_core.looks_like_sent_prompt("Task: collect basic information about this computer and save it for the report."),
      "S6 user prompt 'Task: ...' is still a prompt (not a header)")

# Stage 3: compare APIs are found after name normalisation
check(pp_core.normalize_name("__imp___strnicmp") in pp_core.COMPARES, "_strnicmp import -> COMPARES")
check(pp_core.normalize_name("__imp__lstrcmpA@8") in pp_core.COMPARES, "lstrcmpA import -> COMPARES")
check(pp_core.normalize_name("__imp__strstr") in pp_core.COMPARES, "strstr import -> COMPARES")

print()
print("%d failure(s)" % len(fails))
sys.exit(1 if fails else 0)

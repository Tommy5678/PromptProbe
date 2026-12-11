"""
blob_decode.py - PromptProbe v4, Stage 1b: find hidden keys, hosts and prompts by DECODING data in the exe file.

Why this exists: the IDA extractor (Stage 1) only decodes what a decode FUNCTION with a visible key array does.
On the blind samples it missed four of five keys: base64, a key that is computed (seed + i*step), an XOR loop
inside main, and a key split into two strings.  This script covers those four cases without IDA: it reads the PE
file (standard library only, runs on the laptop; the exe is only READ, never run) and tries a small family of
generic decoders on data that the code refers to:

  1. single-byte XOR              text[i] = blob[i] ^ k
  2. arithmetic-key XOR           text[i] = blob[i] ^ ((a + i*b) & 0xff)      (a rolling key, a counter, k = b = 0 ...)
  3. base64                       printable strings that are valid base64
  4. adjacent strings joined      "AIzaSyA..." + "...rest" stored next to each other in .rdata
  (repeating multi-byte XOR keys are already handled by the IDA stage.)

A decoding is only reported when the result is interesting by the SAME rules the IDA stage uses (patterns.py:
provider key format, provider host, model name, prompt-like sentence).  No sample-specific knowledge.

"Referenced" = the address of the blob appears as a 32-bit constant in the code section (push / mov / lea of an
absolute address in 32-bit x86 code).  A blob nothing refers to is a leftover (decoy-like).  This is weaker than the
IDA data-flow answer "this key reaches a network call", and the output says so (field "evidence").

Usage:  python extractor/blob_decode.py samples/bin/S1.exe [more.exe ...] [--out DIR]
Output: one JSON per exe in DIR (default results/blob), and a one-line summary on screen.
Python 3.9 compatible, standard library only.
"""
import base64
import json
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import patterns  # noqa: E402

MIN_LEN = 12            # shortest decoded text we report
MAX_LEN = 1200          # longest blob we decode
B64_RE = re.compile(rb"[A-Za-z0-9+/]{16,}={0,2}")


# ---------------------------------------------------------------------------
# PE reading (32-bit and 64-bit, sections only)
# ---------------------------------------------------------------------------
class PE(object):
    def __init__(self, data):
        self.data = data
        if data[:2] != b"MZ":
            raise ValueError("not a PE file")
        pe = struct.unpack_from("<I", data, 0x3C)[0]
        if data[pe:pe + 4] != b"PE\0\0":
            raise ValueError("no PE header")
        nsec, = struct.unpack_from("<H", data, pe + 6)
        optsize, = struct.unpack_from("<H", data, pe + 20)
        opt = pe + 24
        magic, = struct.unpack_from("<H", data, opt)
        self.is64 = magic == 0x20B
        self.base = struct.unpack_from("<Q", data, opt + 24)[0] if self.is64 else struct.unpack_from("<I", data, opt + 28)[0]
        sec = opt + optsize
        self.sections = []
        for i in range(nsec):
            name, vsize, va, rsize, rptr = struct.unpack_from("<8sIIII", data, sec + 40 * i)
            flags, = struct.unpack_from("<I", data, sec + 40 * i + 36)
            self.sections.append({"name": name.rstrip(b"\0").decode("latin-1"), "va": va, "vsize": vsize,
                                  "raw": rptr, "rsize": rsize, "flags": flags})

    def is_code(self, s):
        return bool(s["flags"] & 0x20000000) or s["name"] == ".text"

    def va_to_off(self, va):
        rva = va - self.base
        for s in self.sections:
            if s["va"] <= rva < s["va"] + max(s["vsize"], s["rsize"]):
                off = s["raw"] + (rva - s["va"])
                if off < s["raw"] + s["rsize"]:
                    return off
        return None

    def section_bytes(self, s):
        return self.data[s["raw"]:s["raw"] + s["rsize"]]

    def data_sections(self):
        return [s for s in self.sections if not self.is_code(s) and s["rsize"] > 0 and s["name"] not in (".idata", ".reloc", ".rsrc", ".tls", ".CRT", ".edata", ".pdata", ".xdata", ".bss")
                and not s["name"].startswith(".debug")]


def pointer_map(pe):
    """{target VA: [VA of a pointer variable that holds it]} for aligned dwords in data sections that point into data."""
    ranges = [(pe.base + s["va"], pe.base + s["va"] + max(s["vsize"], s["rsize"])) for s in pe.data_sections()]
    lo, hi = min(r[0] for r in ranges), max(r[1] for r in ranges)
    out = {}
    for s in pe.data_sections():
        raw = pe.section_bytes(s)
        for i in range(0, len(raw) - 3, 4):
            v = struct.unpack_from("<I", raw, i)[0]
            if lo <= v < hi:
                out.setdefault(v, []).append(pe.base + s["va"] + i)
    return out


def code_references(pe):
    """Set of virtual addresses that occur as 32-bit constants in the code and point into a data section."""
    ranges = [(pe.base + s["va"], pe.base + s["va"] + max(s["vsize"], s["rsize"])) for s in pe.data_sections()]
    lo, hi = min(r[0] for r in ranges), max(r[1] for r in ranges)
    refs = set()
    for s in pe.sections:
        if not pe.is_code(s):
            continue
        code = pe.section_bytes(s)
        for i in range(0, len(code) - 3):
            v = struct.unpack_from("<I", code, i)[0]
            if lo <= v < hi:
                refs.add(v)
    return refs


# ---------------------------------------------------------------------------
# interesting?
# ---------------------------------------------------------------------------
def printable(c):
    return 32 <= c < 127 or c in (9, 10, 13)


def classify(text):
    """Which of key / host / model / path / prompt does this text look like? ({} = nothing)."""
    a = patterns.analyse_string(text)
    kinds = {}
    if a["keys"]:
        kinds["keys"] = [k for _p, k in a["keys"]]
    if a["hosts"]:
        kinds["hosts"] = a["hosts"]
    if a["models"]:
        kinds["models"] = a["models"]
    if a["paths"]:
        kinds["paths"] = a["paths"]
    if a["prompt"]:
        kinds["prompt"] = True
    return kinds


def cut_printable(bs):
    n = 0
    while n < len(bs) and printable(bs[n]):
        n += 1
    return bs[:n]


# ---------------------------------------------------------------------------
# decoders
# ---------------------------------------------------------------------------
def xor_family(blob, found):
    """Single-byte XOR and arithmetic-key XOR (key[i] = a + i*b).  Yields (method, params, text)."""
    n = min(len(blob), MAX_LEN)
    if n < MIN_LEN:
        return
    # how much of the blob does not look like text already?  (plain text is not our job)
    if sum(1 for c in blob[:16] if printable(c)) >= 15:
        return
    b0, b1, b2, b3 = blob[0], blob[1], blob[2], blob[3]
    for b in range(256):                         # b = 0 is the single-byte XOR case
        for a in range(256):
            if not (printable(b0 ^ a) and printable(b1 ^ ((a + b) & 255))
                    and printable(b2 ^ ((a + 2 * b) & 255)) and printable(b3 ^ ((a + 3 * b) & 255))):
                continue
            if a == 0 and b == 0:
                continue                         # identity = plain text, not a decoding
            dec = bytes(blob[i] ^ ((a + i * b) & 255) for i in range(n))
            txt = cut_printable(dec)
            # padding after an array is NUL: encoded NULs decode to key bytes, so cut at the first run of two NULs
            for i in range(len(txt) - 1):
                if blob[i] == 0 and blob[i + 1] == 0:
                    txt = txt[:i]
                    break
            while len(txt) > 0 and blob[len(txt) - 1] == 0:
                txt = txt[:-1]
            if len(txt) < MIN_LEN:
                continue
            yield ("xor" if b == 0 else "xor_arith", {"a": a, "step": b}, txt.decode("latin-1"))


def base64_strings(chunk):
    """Printable base64 runs inside a data chunk -> decoded text when it is readable."""
    for m in B64_RE.finditer(chunk):
        s = m.group(0)
        # a run that is also ordinary text (all letters, no digits or +/) is rarely base64: still try, filter later
        pad = (-len(s.rstrip(b"="))) % 4
        try:
            dec = base64.b64decode(s.rstrip(b"=") + b"=" * pad)
        except Exception:
            continue
        txt = cut_printable(dec)
        if len(txt) >= MIN_LEN and len(txt) >= 0.9 * len(dec):
            yield m.start(), s.decode("latin-1"), txt.decode("latin-1")


def c_strings(chunk, base_off):
    """[(offset, bytes)] of NUL-terminated printable ASCII strings of length >= 4."""
    out = []
    for m in re.finditer(rb"[\x20-\x7e\t\r\n]{4,}", chunk):
        out.append((base_off + m.start(), m.group(0)))
    return out


# ---------------------------------------------------------------------------
def analyse(path):
    with open(path, "rb") as f:
        data = f.read()
    pe = PE(data)
    refs = code_references(pe)
    ptrs = pointer_map(pe)

    def referenced(va):
        """used by code directly, or through a pointer variable that the code uses"""
        return va in refs or any(p in refs for p in ptrs.get(va, []))
    results = []
    seen = set()

    def add(method, params, text, va, extra=None):
        kinds = classify(text)
        if not kinds:
            return
        key = (method, text)
        if key in seen:
            return
        seen.add(key)
        rec = {"method": method, "params": params, "text": text, "va": "0x%x" % va if va else None,
               "referenced": referenced(va) if va else None, "kinds": kinds,
               "evidence": "decoded from the file; referenced by code = %s (not a data-flow proof)" % (referenced(va) if va else "n/a")}
        if extra:
            rec.update(extra)
        results.append(rec)

    for s in pe.data_sections():
        raw = pe.section_bytes(s)
        sec_base_va = pe.base + s["va"]
        # --- 1/2: blobs that the code refers to
        starts = sorted(v for v in refs if sec_base_va <= v < sec_base_va + len(raw))
        for va in starts:
            off = va - sec_base_va
            blob = raw[off:off + MAX_LEN]
            if len(blob) < MIN_LEN:
                continue
            for method, params, text in xor_family(blob, None):
                add(method, params, text, va)
        # --- 3: base64 text anywhere in the section
        for off, enc, txt in base64_strings(raw):
            add("base64", {"encoded": enc[:60] + ("..." if len(enc) > 60 else "")}, txt, sec_base_va + off)
        # --- 4: adjacent plain strings joined (a value stored in pieces)
        strs = c_strings(raw, 0)
        for i in range(len(strs)):
            acc = b""
            for j in range(i, min(i + 3, len(strs))):
                # only strings that follow each other directly (NUL separator, same section)
                if j > i and strs[j][0] != strs[j - 1][0] + len(strs[j - 1][1]) + 1:
                    break
                acc += strs[j][1]
                if j == i:
                    continue
                txt = acc.decode("latin-1")
                kinds = classify(txt)
                if kinds.get("keys") and not any(classify(p[1].decode("latin-1")).get("keys") for p in strs[i:j + 1]):
                    add("adjacent_join", {"pieces": j - i + 1}, txt, sec_base_va + strs[i][0])
    return {"file": os.path.basename(path), "n_sections": len(pe.sections), "n_code_refs": len(refs), "blobs": results}


def summary(res):
    keys = [(k, b["referenced"]) for b in res["blobs"] for k in b["kinds"].get("keys", [])]
    hosts = sorted({h for b in res["blobs"] for h in b["kinds"].get("hosts", [])})
    prompts = [b["text"] for b in res["blobs"] if b["kinds"].get("prompt")]
    return keys, hosts, prompts


def main():
    args = [a for a in sys.argv[1:]]
    out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "blob")
    if "--out" in args:
        i = args.index("--out")
        out_dir = args[i + 1]
        del args[i:i + 2]
    os.makedirs(out_dir, exist_ok=True)
    for p in args:
        res = analyse(p)
        name = os.path.splitext(os.path.basename(p))[0]
        with open(os.path.join(out_dir, name + ".json"), "w", encoding="utf-8") as f:
            json.dump(res, f, indent=1)
        keys, hosts, prompts = summary(res)
        print("%-4s %2d decodings | keys %s | hosts %s | prompts %d" % (
            name, len(res["blobs"]), [(k[:14] + "..", r) for k, r in keys], hosts, len(prompts)))


if __name__ == "__main__":
    main()

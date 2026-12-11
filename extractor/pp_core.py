"""
pp_core.py - the parts of the PromptProbe extractor that do NOT need IDA:
API tables, name normalisation, XOR brute-force decoding, string reading
from raw bytes, and building the final summary.

Kept separate so it can be unit-tested on the laptop (test_pp_core.py) and
imported by the IDA script on the lab server.  Python 3.9 compatible,
standard library only.
"""
import re

import patterns

# ---------------------------------------------------------------------------
# Network sinks: API name -> (number of stack args, {arg index: role})
# Roles are only labels for the report; every argument is sliced.
# ---------------------------------------------------------------------------
SINKS = {
    "InternetOpenA": (5, {0: "user_agent"}),
    "InternetOpenW": (5, {0: "user_agent"}),
    "InternetConnectA": (8, {1: "host", 2: "port", 3: "user", 4: "password"}),
    "InternetConnectW": (8, {1: "host", 2: "port", 3: "user", 4: "password"}),
    "HttpOpenRequestA": (8, {1: "verb", 2: "path"}),
    "HttpOpenRequestW": (8, {1: "verb", 2: "path"}),
    "HttpAddRequestHeadersA": (4, {1: "headers"}),
    "HttpAddRequestHeadersW": (4, {1: "headers"}),
    "HttpSendRequestA": (5, {1: "headers", 3: "body"}),
    "HttpSendRequestW": (5, {1: "headers", 3: "body"}),
    "HttpSendRequestExA": (5, {}),
    "InternetOpenUrlA": (6, {1: "url", 2: "headers"}),
    "InternetOpenUrlW": (6, {1: "url", 2: "headers"}),
    "InternetWriteFile": (4, {1: "body"}),
    "WinHttpOpen": (5, {0: "user_agent"}),
    "WinHttpConnect": (4, {1: "host", 2: "port"}),
    "WinHttpOpenRequest": (7, {1: "verb", 2: "path"}),
    "WinHttpAddRequestHeaders": (4, {1: "headers"}),
    "WinHttpSendRequest": (7, {1: "headers", 3: "body"}),
    "WinHttpWriteData": (4, {1: "body"}),
    "URLDownloadToFileA": (5, {1: "url"}),
    "URLDownloadToFileW": (5, {1: "url"}),
    "send": (4, {1: "body"}),
}

# ---------------------------------------------------------------------------
# String-building calls that WRITE their destination buffer from their
# source arguments (the Lab 4 "calls do not write through pointer arguments"
# limitation is lifted exactly for these):
#   name -> (dest index, [source indexes], format index or None, first vararg index or None)
# ---------------------------------------------------------------------------
_PRINTF = (0, [], 1, 2)
_SNPRINTF = (0, [], 2, 3)
_COPY = (0, [1], None, None)
WRITERS = {
    "wsprintfA": _PRINTF, "wsprintfW": _PRINTF, "sprintf": _PRINTF, "swprintf": _PRINTF,
    "_sprintf": _PRINTF, "__mingw_sprintf": _PRINTF, "_swprintf": _PRINTF,
    "snprintf": _SNPRINTF, "_snprintf": _SNPRINTF, "_snwprintf": _SNPRINTF,
    "__mingw_snprintf": _SNPRINTF, "StringCchPrintfA": _SNPRINTF, "StringCchPrintfW": _SNPRINTF,
    "lstrcpyA": _COPY, "lstrcpyW": _COPY, "lstrcatA": _COPY, "lstrcatW": _COPY,
    "lstrcpynA": _COPY, "lstrcpynW": _COPY, "strcpy": _COPY, "strcat": _COPY,
    "strncpy": _COPY, "strncat": _COPY, "wcscpy": _COPY, "wcscat": _COPY,
    "wcsncpy": _COPY, "memcpy": _COPY, "memmove": _COPY, "RtlMoveMemory": _COPY,
    "StringCchCopyA": (0, [2], None, None), "StringCchCopyW": (0, [2], None, None),
    "StringCchCatA": (0, [2], None, None), "StringCchCatW": (0, [2], None, None),
    "MultiByteToWideChar": (4, [2], None, None), "WideCharToMultiByte": (4, [2], None, None),
}

# ---------------------------------------------------------------------------
# String COMPARISONS (Stage 3, reply learning).  A sample decides what to do by
# comparing the LLM reply with constants: strstr(reply, "RUN_NOTEPAD"),
# lstrcmpA(action, "write_file"), _strnicmp(cmd, "echo ", 5) ...  Collecting
# those constants tells us which replies the sample understands.
#   name (after normalize_name, so "_strnicmp" -> "strnicmp") ->
#       (kind, index of the length argument or None)
#   kind: "contains" (strstr), "equals" (strcmp), "prefix" (strncmp)
# Arguments 0 and 1 are both sliced; whichever resolves to constants is the
# "word" the reply is checked against.
# ---------------------------------------------------------------------------
COMPARES = {
    "strstr": ("contains", None), "wcsstr": ("contains", None),
    "StrStrA": ("contains", None), "StrStrIA": ("contains", None),
    "StrStrW": ("contains", None), "StrStrIW": ("contains", None),
    "strcmp": ("equals", None), "stricmp": ("equals", None), "strcmpi": ("equals", None),
    "wcscmp": ("equals", None), "wcsicmp": ("equals", None),
    "lstrcmpA": ("equals", None), "lstrcmpiA": ("equals", None),
    "lstrcmpW": ("equals", None), "lstrcmpiW": ("equals", None),
    "StrCmpA": ("equals", None), "StrCmpIA": ("equals", None),
    "StrCmpW": ("equals", None), "StrCmpIW": ("equals", None),
    "strncmp": ("prefix", 2), "strnicmp": ("prefix", 2), "wcsncmp": ("prefix", 2),
    "wcsnicmp": ("prefix", 2), "memcmp": ("prefix", 2),
    "StrCmpNA": ("prefix", 2), "StrCmpNIA": ("prefix", 2),
}


def normalize_name(name):
    """'__imp__InternetOpenA@20' / '_lstrcpyA@8' / 'j_wsprintfA' -> 'InternetOpenA' ..."""
    if not name:
        return ""
    n = name
    for p in ("__imp__", "__imp_", "_imp__", "_imp_", "j_"):
        if n.startswith(p):
            n = n[len(p):]
    n = re.sub(r"@\d+$", "", n)
    # Strip leading underscores one at a time, stopping as soon as the name is
    # one we know (some known names, like "_snprintf", start with "_").
    while n.startswith("_") and n not in WRITERS and n not in SINKS:
        n = n[1:]
    return n


def count_format_args(fmt):
    """Number of arguments a printf-style format string consumes (from Lab 4)."""
    n, i = 0, 0
    while i < len(fmt):
        if fmt[i] != "%":
            i += 1
            continue
        i += 1
        if i < len(fmt) and fmt[i] == "%":
            i += 1
            continue
        while i < len(fmt) and fmt[i] in "-+ #0123456789.*":
            if fmt[i] == "*":
                n += 1
            i += 1
        while i < len(fmt) and fmt[i] in "hlLqjztwI":
            i += 1
        i += 1
        n += 1
    return n


# ---------------------------------------------------------------------------
# Reading strings from raw bytes
# ---------------------------------------------------------------------------
def _printable(c):
    return 32 <= c < 127 or c in (9, 10, 13)


def read_c_string(data, min_len=1):
    """(text, 'ascii' | 'utf16') for a NUL-terminated string at the start of
    `data`, or (None, None).  UTF-16LE is tried when the ASCII string is very short."""
    if not data:
        return None, None
    end = data.find(b"\x00")
    ascii_part = data if end < 0 else data[:end]
    if len(ascii_part) >= max(min_len, 2) and all(_printable(c) for c in ascii_part):
        return ascii_part.decode("latin-1"), "ascii"
    # UTF-16LE: printable byte, 0x00, printable byte, 0x00 ...
    chars = []
    for i in range(0, len(data) - 1, 2):
        lo, hi = data[i], data[i + 1]
        if lo == 0 and hi == 0:
            break
        if hi != 0 or not _printable(lo):
            chars = None
            break
        chars.append(chr(lo))
    if chars and len(chars) >= max(min_len, 2):
        return "".join(chars), "utf16"
    return None, None


# ---------------------------------------------------------------------------
# XOR decoding (brute force over the key bytes found in the decode function)
# ---------------------------------------------------------------------------
def printable_ratio(bs):
    if not bs:
        return 0.0
    return sum(1 for c in bs if _printable(c)) / float(len(bs))


def xor_bytes(blob, key):
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(blob))


def try_xor_decode(blob, key_sources, lengths=None, max_key_len=32):
    """Tries to decode `blob` with keys taken from `key_sources` (a list of
    byte strings: candidate key arrays read from the decoder function, or a
    single byte for `xor reg, imm`).
    For each source, key lengths 1..max_key_len are tried; the key giving the
    LONGEST fully printable text wins (ties: the shortest key).
    `lengths`: candidate blob lengths (immediate arguments of the decode
    call); None = decode until the text stops being printable.
    Returns (text, key_bytes) or (None, None)."""
    best = None
    cand_lengths = [l for l in (lengths or []) if 0 < l <= len(blob)] or [None]
    for src in key_sources:
        for k in range(1, min(max_key_len, len(src)) + 1):
            key = src[:k]
            if all(b == 0 for b in key):
                continue
            for L in cand_lengths:
                part = blob[:L] if L else blob[:4096]
                dec = xor_bytes(part, key)
                if L is None:                       # cut at first non-printable byte
                    cut = 0
                    while cut < len(dec) and _printable(dec[cut]):
                        cut += 1
                    dec = dec[:cut]
                if len(dec) < 4 or printable_ratio(dec) < 1.0:
                    continue
                if sum(chr(c).isalpha() for c in dec) < 0.5 * len(dec):
                    continue
                # longest readable text first (a wrong key length breaks the text
                # early), then the shortest key (k=12 can also "work" when it
                # repeats the real 6-byte key)
                score = (-len(dec), k)
                if best is None or score < best[0]:
                    best = (score, dec.decode("latin-1"), key)
    if best is None:
        return None, None
    return best[1], best[2]


# ---------------------------------------------------------------------------
# Stack strings (string built with immediate stores: key[0]='h'; key[1]='f'; ...)
# ---------------------------------------------------------------------------
def string_at(byte_map, start, min_len=4):
    """byte_map: {stack offset: byte value} collected from `mov [stack], imm`
    stores in one function.  Returns the printable string that starts at
    `start` (ends at a 0 byte or a gap), or None if shorter than min_len."""
    out, off = [], start
    while off in byte_map and byte_map[off] != 0:
        c = byte_map[off]
        if not _printable(c):
            return None
        out.append(chr(c))
        off += 1
    return "".join(out) if len(out) >= min_len else None


def all_stack_strings(byte_map, min_len=4):
    """Every stack string in byte_map: [(start offset, text)]."""
    found, offs = [], sorted(byte_map)
    for off in offs:
        if off - 1 in byte_map and byte_map[off - 1] != 0:
            continue                                   # not the start of a run
        s = string_at(byte_map, off, min_len)
        if s:
            found.append((off, s))
    return found


# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------
HEADER_LINE_RE = re.compile(r"^[A-Za-z][A-Za-z0-9-]*: \S")
KNOWN_HEADERS = {"authorization", "content-type", "user-agent", "accept", "x-api-key",
                 "x-goog-api-key", "anthropic-version", "host", "connection"}


def looks_like_http_headers(s):
    """True for HTTP header text such as
    'Authorization: Bearer %s\\r\\nContent-Type: application/json\\r\\n'.
    Every line must look like 'Name: value', AND the text must use \\r\\n line
    ends or start with a well-known header name - so a prompt like
    'Task: collect basic information ...' is NOT treated as a header."""
    lines = [l for l in s.split("\r\n") if l.strip()]
    if not lines or not all(HEADER_LINE_RE.match(l) for l in lines):
        return False
    first_name = lines[0].split(":", 1)[0].lower()
    return "\r\n" in s or first_name in KNOWN_HEADERS


def looks_like_sent_prompt(s):
    """Prompt test for strings PROVEN to reach a request body/headers by data
    flow: the context already says 'this goes to the LLM', so a weaker test
    than patterns.looks_like_prompt is enough (>= 20 chars, >= 4 words,
    mostly letters).  HTTP header templates also reach the request, but are
    not prompts (they were 2 false positives in the first IDA run)."""
    if looks_like_http_headers(s):
        return False
    if patterns.looks_like_prompt(s):
        return True
    t = s.strip()
    if len(t) < 20 or len(t.split()) < 4:
        return False
    letters = sum(c.isalpha() or c.isspace() for c in t)
    return letters / float(len(t)) >= 0.8


def build_summary(reaching_strings, all_candidate_strings):
    """reaching_strings: texts that reach at least one network sink argument.
    all_candidate_strings: every interesting text in the binary (plain + decoded).
    Returns the summary dict used by eval/score.py."""
    keys_sent, hosts, paths, models, prompts = [], set(), set(), set(), []
    for s in reaching_strings:
        for _, k in patterns.find_keys(s):
            if k not in keys_sent:
                keys_sent.append(k)
        hosts.update(patterns.find_hosts(s))
        paths.update(patterns.find_paths(s))
        models.update(patterns.find_models(s))
        if looks_like_sent_prompt(s) and s not in prompts:
            prompts.append(s)
    all_keys = []
    for s in all_candidate_strings:
        for _, k in patterns.find_keys(s):
            if k not in all_keys:
                all_keys.append(k)
    decoys = [k for k in all_keys if k not in keys_sent]
    return {
        "keys_sent": keys_sent,
        "decoys": decoys,
        "hosts": sorted(hosts),
        "paths": sorted(paths),
        "models": sorted(models),
        "prompts": prompts,
    }

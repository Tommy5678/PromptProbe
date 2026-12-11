"""
promptprobe_extract.py - PromptProbe Stage 1: static extraction (IDAPython,
headless, Python 3.9).

QUESTION IT ANSWERS
  Which API keys, endpoints, models and prompts in this binary actually
  REACH a network call?  (A regex can find key-looking strings; only data
  flow can tell that a key is sent - and that a decoy is not.)

HOW (built on the Lab 4 data-dependence code in lab4_plugin.py)
  1. Network sinks: every call to InternetConnectA, HttpSendRequestA,
     WinHttpOpenRequest, ...  Imports are called indirectly
     (mov eax, ds:__imp_X ; call eax), so the call target is found by asking
     Lab 4's reaching definitions which instruction last set eax.
  2. Backward slice of every sink argument over Lab 4's reaching definitions
     (per function, intraprocedural - exactly the Lab 4 graph) until we reach
     an "origin": a string constant, a buffer address (lea / offset of a
     buffer), a function parameter, an immediate, or a call's return value.
  3. Extensions beyond Lab 4:
     a) BUFFER PROPAGATION.  Lab 4 assumes calls never write memory through
        pointer arguments.  For string-building calls (wsprintfA/W, lstrcpyA,
        lstrcatA, strcpy, memcpy, MultiByteToWideChar, ...) we model the write:
        if a sink argument points to buffer B, every such call whose
        DESTINATION is B contributes its SOURCE arguments (and the format
        string's varargs) to the slice.
     b) INTERPROCEDURAL.  A slice that ends in a function parameter continues
        at every call site of that function (bounded depth).  A buffer passed
        to a local helper (e.g. build_body(body, ...)) is followed INTO the
        helper, and the helper's parameters are mapped back to that call site.
     c) XOR DECODING.  A local function with an xor inside a loop is treated as
        a decoder.  For each call to it we take the constant data blob, the
        immediate length and the key bytes the decoder references, brute-force
        the key length (pp_core.try_xor_decode) and use the decoded text as
        what that call writes into its destination buffer.
     d) STACK STRINGS.  A stack buffer filled with immediate stores
        (key[0]='h'; key[1]='f'; ... -> mov byte ptr [ebp-X], imm) is
        rebuilt from those stores (same idea as FLOSS stack strings).
  4. Candidates: all strings in the binary (ASCII + UTF-16) plus decoded
     strings, matched with the regexes in patterns.py; each is marked
     reaches_network true/false.  Keys that never reach a sink = decoys.
  5. Stage 3 input ("reply_checks"): every string comparison (strstr,
     lstrcmpA, _strnicmp ...) with the constants that reach it = the words
     the sample looks for in the LLM reply (see explorer/learn_replies.py).

USAGE (lab server, see run_on_server.sh)
  idat -c -A -L<log> -S"promptprobe_extract.py <out_dir>" sample.exe
Output: <out_dir>/<sample>.json  (same "summary" layout as baseline_strings.py)

Python 3.9 compatible.  Needs lab4_plugin.py, pp_core.py, patterns.py next to it.
"""
import json
import os
import re
import sys
import time
import traceback

import idaapi
import idautils
import idc
import ida_auto
import ida_bytes
import ida_funcs
import ida_kernwin
import ida_nalt
import ida_pro
import ida_segment
import ida_ua


def _script_dir():
    try:
        return os.path.dirname(os.path.abspath(__file__))
    except NameError:
        return os.path.dirname(os.path.abspath(idc.ARGV[0])) if idc.ARGV else os.getcwd()


# If a helper module is missing, say so in the log and close IDA right away
# (otherwise headless idat would sit idle until run_on_server.sh's timeout).
try:
    SCRIPT_DIR = _script_dir()
    if SCRIPT_DIR not in sys.path:
        sys.path.insert(0, SCRIPT_DIR)
    import lab4_plugin as lab4  # noqa: E402  (Lab 4 data dependence, reused as-is)
    import patterns  # noqa: E402
    import pp_core  # noqa: E402
except Exception:
    print("[PromptProbe] ERROR importing helper modules (lab4_plugin.py, patterns.py, pp_core.py "
          "must be next to this script):\n" + traceback.format_exc())
    if not ida_kernwin.is_idaq():
        ida_pro.qexit(1)
    raise

MAX_DEPTH = 6            # interprocedural / buffer-chain depth limit
MAX_SLICE_STEPS = 600    # per backward slice
SKIP_REG_FAMILIES = ("esp", "ebp", "eflags")


def log(msg):
    print("[PromptProbe] " + msg)


# ---------------------------------------------------------------------------
# Per-function Lab 4 analysis (cached)
# ---------------------------------------------------------------------------
class FuncInfo(object):
    """Lab 4 results for one function: instructions, CFG edges, def/use per
    instruction and the reaching-definitions state before each instruction."""

    def __init__(self, func):
        self.func = func
        self.start = func.start_ea
        self.insns, self.edges = lab4.analyze_cfg(func)
        self.ctx = lab4.FuncCtx(func)
        self.du = dict((ea, lab4.defuse(ea, self.ctx)) for ea in self.insns)
        self.IN = lab4.reaching_definitions(func.start_ea, self.insns, self.edges, self.du)

    def name(self):
        return idc.get_func_name(self.start) or ("sub_%x" % self.start)


_FUNCS = {}


def finfo(ea):
    f = ida_funcs.get_func(ea)
    if f is None:
        return None
    if f.start_ea not in _FUNCS:
        _FUNCS[f.start_ea] = FuncInfo(f)
    return _FUNCS[f.start_ea]


def decode(ea):
    insn = ida_ua.insn_t()
    if ida_ua.decode_insn(insn, ea) <= 0:
        return None
    return insn


def mnem(ea):
    return (idc.print_insn_mnem(ea) or "").lower()


# ---------------------------------------------------------------------------
# Imports and call targets
# ---------------------------------------------------------------------------
IMPORTS = {}      # IAT slot address -> normalised API name


def load_imports():
    for i in range(ida_nalt.get_import_module_qty()):
        def cb(ea, name, ordinal):
            if name:
                IMPORTS[ea] = pp_core.normalize_name(name)
            return True
        ida_nalt.enum_import_names(i, cb)
    log("%d imported functions" % len(IMPORTS))


def name_of_target(t):
    """API / function name for a call target address (follows jmp-thunks)."""
    if t in IMPORTS:
        return IMPORTS[t], None
    f = ida_funcs.get_func(t)
    if f is not None and f.start_ea == t:
        first = decode(t)
        if first is not None and mnem(t) == "jmp" and first.ops[0].type == ida_ua.o_mem:
            if first.ops[0].addr in IMPORTS:                 # jmp ds:__imp_X thunk
                return IMPORTS[first.ops[0].addr], None
        if f.flags & ida_funcs.FUNC_THUNK:
            # IDA returns [target, fptr]; for "jmp ds:[IAT]" target is BADADDR and
            # the IAT slot is in fptr.  Accept a plain address too, to be safe.
            res = ida_funcs.calc_thunk_func_target(f)
            cands = list(res) if isinstance(res, (list, tuple)) else [res]
            for real in cands:
                if isinstance(real, int) and real != idaapi.BADADDR and real in IMPORTS:
                    return IMPORTS[real], None
        return pp_core.normalize_name(idc.get_name(t)), f.start_ea      # local function
    return pp_core.normalize_name(idc.get_name(t)), None


def call_target(ea, fi=None):
    """(name, local_function_start or None) for the call at ea."""
    insn = decode(ea)
    if insn is None:
        return "", None
    op = insn.ops[0]
    if op.type in (ida_ua.o_near, ida_ua.o_far):
        return name_of_target(op.addr)
    if op.type == ida_ua.o_mem:                               # call ds:__imp_X
        if op.addr in IMPORTS:
            return IMPORTS[op.addr], None
        return name_of_target(ida_bytes.get_wide_dword(op.addr))
    if op.type == ida_ua.o_reg:                               # mov eax, ds:__imp_X ; call eax
        rname = lab4.reg(op.reg)
        defs = set()
        if fi is not None and ea in fi.IN:
            keys = lab4.reg_keys(rname)
            if keys:
                defs = set(fi.IN[ea].get(keys[0], lab4.START_SET)) - lab4.START_SET
        if not defs:                                          # cheap fallback: look back a few insns
            prev = ea
            for _ in range(6):
                prev = idc.prev_head(prev)
                if prev == idaapi.BADADDR:
                    break
                if idc.print_operand(prev, 0).lower() == rname and mnem(prev) == "mov":
                    defs = set([prev])
                    break
                if mnem(prev) in ("call", "jmp", "ret", "retn"):
                    break
        for d in defs:
            dinsn = decode(d)
            if dinsn is None or mnem(d) != "mov":
                continue
            src = dinsn.ops[1]
            if src.type == ida_ua.o_mem and src.addr in IMPORTS:
                return IMPORTS[src.addr], None
            if src.type == ida_ua.o_imm:
                return name_of_target(src.value)
    return "", None


def callers_of(fstart):
    """[(FuncInfo, call ea)] for every direct call to the function at fstart."""
    out = []
    for x in idautils.CodeRefsTo(fstart, 0):
        if mnem(x) == "call":
            fi = finfo(x)
            if fi is not None:
                out.append((fi, x))
    return out


def arg_keys(fi, call_ea, index):
    """Lab 4 stack keys of stack argument `index` at a call (arg 0 = [esp])."""
    return lab4.stack_keys(fi.ctx.spd(call_ea) + 4 * index, 4)


_NARGS = {}


def local_nargs(fstart):
    """Number of stack arguments of a local function.  Uses Lab 4's
    infer_prototype, AND counts the highest [ebp+X] parameter the function
    reads (cdecl functions have argsize 0, so the prototype alone depends on
    IDA's frame info).  0 means unknown -> assume 4."""
    if fstart in _NARGS:
        return _NARGS[fstart]
    n = 0
    f = ida_funcs.get_func(fstart)
    p = lab4.infer_prototype(f) if f is not None else None
    if p is not None:
        n = p.stack_bytes // 4
    for ea in idautils.FuncItems(fstart):
        insn = decode(ea)
        if insn is None:
            continue
        for op in lab4.operands(insn):
            if op.type != ida_ua.o_displ:
                continue
            base = lab4.x86_base_reg(op)
            if base is not None and lab4.reg(base) == "ebp" and lab4.x86_index_reg(op) is None:
                disp = lab4.to_signed32(op.addr)
                if disp >= 8:                          # [ebp+8] = arg 0, [ebp+0xc] = arg 1 ...
                    n = max(n, (disp - 8) // 4 + 1)
    if n == 0:
        n = 4
    _NARGS[fstart] = min(n, 16)
    return _NARGS[fstart]


# ---------------------------------------------------------------------------
# Addresses: string constant, buffer or data blob?
# ---------------------------------------------------------------------------
def classify_addr(x):
    """('str', x, text, enc) | ('buf', 'global', x) | ('data', x) | ('code', x) | None"""
    seg = ida_segment.getseg(x)
    if seg is None:
        return None
    if seg.type == ida_segment.SEG_CODE:
        return ("code", x)
    segname = (ida_segment.get_segm_name(seg) or "").lower()
    if not ida_bytes.is_loaded(x) or seg.type == ida_segment.SEG_BSS or "bss" in segname:
        return ("buf", "global", x)
    if (seg.perm & ida_segment.SEGPERM_WRITE) and ida_bytes.get_byte(x) == 0:
        return ("buf", "global", x)                    # zeroed writable buffer in .data
    n = min(4096, seg.end_ea - x)
    data = ida_bytes.get_bytes(x, n) or b""
    text, enc = pp_core.read_c_string(data, min_len=2)
    if text is not None:
        return ("str", x, text, enc)
    return ("data", x)


def read_blob(x, n=4096):
    seg = ida_segment.getseg(x)
    if seg is None:
        return b""
    return ida_bytes.get_bytes(x, min(n, seg.end_ea - x)) or b""


# ---------------------------------------------------------------------------
# Backward slice inside one function (over Lab 4 reaching definitions)
# ---------------------------------------------------------------------------
def entry_origin(fi, key):
    """A use that reaches function entry: a stack parameter ([esp+4] at entry = arg 0)."""
    if key[0] == "s" and key[1] >= 4:
        return ("param", fi.start, (key[1] - 4) // 4)
    return None


def def_origin(fi, d, work):
    """What does the defining instruction d produce?  Either returns origins
    or queues d's own uses for further slicing."""
    insn = decode(d)
    if insn is None:
        return set([("unknown",)])
    m = mnem(d)
    if m == "call":
        return set([("ret", d)])
    if m == "lea":
        keys = lab4.operand_keys(fi.ctx, insn, 1)[0]
        if keys and keys[0][0] == "s":
            return set([("buf", "stack", (fi.start, min(k[1] for k in keys)))])
        if keys and keys[0][0] == "g":
            c = classify_addr(keys[0][2])
            return set([c]) if c else set([("unknown",)])
        return set([("unknown",)])
    ops = lab4.operands(insn)
    # only plain data moves turn an immediate into an origin ("mov [esp+4], offset aKey");
    # arithmetic like "add eax, 4" must keep following eax
    if m in ("mov", "push") and ops and ops[-1].type == ida_ua.o_imm:
        v = ops[-1].value & 0xFFFFFFFF
        c = classify_addr(v)
        return set([c]) if c and c[0] != "code" else set([("imm", v)])
    if m in ("mov", "movzx", "movsx", "push") and ops:
        src = ops[-1]
        if src.type == ida_ua.o_mem and lab4.x86_index_reg(src) is None:
            ptr = ida_bytes.get_wide_dword(src.addr)          # load of a global pointer variable
            c = classify_addr(ptr)
            if c is not None and c[0] == "str":
                return set([c])
            return set([("gvar", src.addr)])
    for k in fi.du[d].uses:
        if k[0] == "r" and k[1] in SKIP_REG_FAMILIES:
            continue
        work.append((d, k))
    return set()


def slice_keys(fi, ea, keys):
    """Origins of the value held in `keys` just before instruction ea."""
    origins, work, seen, steps = set(), [(ea, k) for k in keys], set(), 0
    while work and steps < MAX_SLICE_STEPS:
        at, key = work.pop()
        if (at, key) in seen:
            continue
        seen.add((at, key))
        steps += 1
        for d in fi.IN.get(at, {}).get(key, lab4.START_SET):
            if d == lab4.START:
                o = entry_origin(fi, key)
                if o is not None:
                    origins.add(o)
            else:
                origins |= def_origin(fi, d, work)
    return origins


_SLICE_CACHE = {}


def slice_arg(fi, call_ea, index):
    k = (fi.start, call_ea, index)
    if k not in _SLICE_CACHE:
        _SLICE_CACHE[k] = slice_keys(fi, call_ea, arg_keys(fi, call_ea, index))
    return _SLICE_CACHE[k]


# ---------------------------------------------------------------------------
# XOR decoder functions
# ---------------------------------------------------------------------------
_DECODERS = {}


def decoder_info(fstart):
    """If the function contains an xor inside a loop, return the candidate key
    byte sources it references; else None."""
    if fstart in _DECODERS:
        return _DECODERS[fstart]
    info = None
    # cheap pre-check before the full Lab 4 analysis: small function with a non-zeroing xor
    items = list(idautils.FuncItems(fstart))
    has_xor = any(mnem(x) == "xor" and idc.print_operand(x, 0) != idc.print_operand(x, 1)
                  for x in items)
    fi = finfo(fstart) if (has_xor and len(items) <= 300) else None
    if fi is not None:
        back = [(b, a) for (a, b) in fi.edges if b <= a]       # back edges = loops
        xor_in_loop, sources = False, []
        for ea in fi.insns:
            insn = decode(ea)
            if insn is None:
                continue
            ops = lab4.operands(insn)
            if mnem(ea) == "xor" and len(ops) == 2 and any(b <= ea <= a for b, a in back):
                same = (ops[0].type == ida_ua.o_reg and ops[1].type == ida_ua.o_reg
                        and ops[0].reg == ops[1].reg)
                if not same:
                    xor_in_loop = True
                    if ops[1].type == ida_ua.o_imm and ops[1].value & 0xFF:
                        sources.append(bytes([ops[1].value & 0xFF]))
            for op in ops:
                addr = None
                if op.type in (ida_ua.o_mem, ida_ua.o_displ) and op.addr:
                    addr = op.addr & 0xFFFFFFFF
                elif op.type == ida_ua.o_imm:
                    addr = op.value & 0xFFFFFFFF
                if addr is not None:
                    c = classify_addr(addr)
                    if c is not None and c[0] in ("data", "str"):
                        blob = read_blob(addr, 32)
                        if blob and blob not in sources:
                            sources.append(blob)
        if xor_in_loop and sources:
            info = {"function": fstart, "key_sources": sources}
    _DECODERS[fstart] = info
    return info


_DECODED_CALLS = {}


def decode_call(fi, call_ea, info):
    """Decodes what a call to a decoder function writes.  Returns
    {"dest": set(origins), "text", "blob", "key"} or None."""
    k = (fi.start, call_ea)
    if k in _DECODED_CALLS:
        return _DECODED_CALLS[k]
    blobs, lengths, dests = [], [], set()
    for i in range(local_nargs(info["function"])):
        for o in slice_arg(fi, call_ea, i):
            if o[0] in ("data", "str"):
                blobs.append(o[1])
            elif o[0] == "imm" and 0 < o[1] <= 65536:
                lengths.append(o[1])
            elif o[0] in ("buf", "param"):
                dests.add(o)
    result = None
    for b in blobs:
        text, key = pp_core.try_xor_decode(read_blob(b), info["key_sources"], lengths or None)
        if text:
            result = {"dest": dests, "text": text, "blob": b, "key": key.hex()}
            break
    _DECODED_CALLS[k] = result
    return result


# ---------------------------------------------------------------------------
# Stack strings: bytes written with "mov byte ptr [ebp-X], imm"
# ---------------------------------------------------------------------------
_STACK_BYTES = {}


def stack_byte_map(fi):
    """{stack offset: byte} of every immediate store to the stack in fi
    (Lab 4 stack keys, so ebp- and esp-based stores use the same offsets)."""
    if fi is None:
        return {}
    if fi.start not in _STACK_BYTES:
        bm = {}
        for ea in fi.insns:
            if mnem(ea) != "mov":
                continue
            insn = decode(ea)
            ops = lab4.operands(insn) if insn is not None else []
            if len(ops) != 2 or ops[1].type != ida_ua.o_imm or \
                    ops[0].type not in (ida_ua.o_displ, ida_ua.o_phrase):
                continue
            keys = lab4.operand_keys(fi.ctx, insn, 0)[0]
            if not keys or keys[0][0] != "s":
                continue
            v = ops[1].value
            for i, k in enumerate(sorted(keys, key=lambda kk: kk[1])):
                bm[k[1]] = (v >> (8 * i)) & 0xFF
        _STACK_BYTES[fi.start] = bm
    return _STACK_BYTES[fi.start]


def many_byte_stores(fea, minimum=6):
    """Cheap test before the full analysis: does the function store at least
    `minimum` immediate bytes ("mov byte ptr [...], imm")?"""
    # Uses the operand's data type, not the display text: IDA often prints
    # "mov [ebp+key], 68h" without "byte ptr" when it knows the variable type.
    n = 0
    for ea in idautils.FuncItems(fea):
        if mnem(ea) != "mov" or idc.get_operand_type(ea, 1) != idc.o_imm:
            continue
        insn = decode(ea)
        if insn is not None and insn.ops[0].dtype == ida_ua.dt_byte and \
                insn.ops[0].type in (ida_ua.o_displ, ida_ua.o_phrase):
            n += 1
            if n >= minimum:
                return True
    return False


# ---------------------------------------------------------------------------
# Resolving origins to strings (buffers, parameters, decoded data)
# ---------------------------------------------------------------------------
def same_buffer(target, origin):
    if target[0] == "param":
        return origin == target
    if target[1] == "stack":
        return origin == target
    addr = target[2]                                           # global buffer
    return (origin[0] == "buf" and origin[1] == "global" and origin[2] == addr) or \
           (origin[0] in ("data", "str") and origin[1] == addr)


def functions_referencing(addr):
    out = set()
    for x in idautils.DataRefsTo(addr):
        f = ida_funcs.get_func(x)
        if f is not None:
            out.add(f.start_ea)
    return out


def buffer_writers(target, found_in):
    """Calls that write buffer `target`.  Yields tuples:
      ("api", fi, call_ea, name, [source arg indexes])
      ("decoded", fi, call_ea, decode_result)
      ("callee", fi, call_ea, callee_start, arg index)"""
    if target[0] == "param":
        funcs = set([target[1]])
    elif target[1] == "stack":
        funcs = set([target[2][0]])
    else:
        funcs = functions_referencing(target[2]) | set([found_in])
    for fstart in sorted(funcs):
        fi = finfo(fstart)
        if fi is None:
            continue
        for c in fi.insns:
            if mnem(c) != "call":
                continue
            name, local = call_target(c, fi)
            if name in pp_core.WRITERS:
                dest_i, srcs, fmt_i, va_i = pp_core.WRITERS[name]
                if not any(same_buffer(target, o) for o in slice_arg(fi, c, dest_i)):
                    continue
                src_idx = list(srcs)
                if fmt_i is not None:
                    src_idx.append(fmt_i)
                    fmts = [o[2] for o in slice_arg(fi, c, fmt_i) if o[0] == "str"]
                    n = max([pp_core.count_format_args(f) for f in fmts] or [4])
                    src_idx += list(range(va_i, va_i + n))
                yield ("api", fi, c, name, src_idx)
            elif local is not None and local != fstart:
                info = decoder_info(local)
                if info is not None:
                    dec = decode_call(fi, c, info)
                    if dec:
                        if any(same_buffer(target, o) for o in dec["dest"]):
                            yield ("decoded", fi, c, dec)
                        continue
                    # looked like a decoder (xor in a loop) but decoded nothing:
                    # treat it as an ordinary helper below
                for i in range(local_nargs(local)):
                    if any(same_buffer(target, o) for o in slice_arg(fi, c, i)):
                        yield ("callee", fi, c, local, i)


def resolve(origins, found_in, depth, ctx=None, visiting=None):
    """Turns origins into the strings they stand for.
    ctx = (callee_start, call_ea, caller FuncInfo) when we are inside a helper
    entered from a specific call site (its parameters map to that site only).
    Returns a list of hits {"text", "addr", "encoding", "how"}."""
    if visiting is None:
        visiting = set()
    hits = []
    if depth <= 0:
        return hits
    for o in origins:
        key = (o, found_in, ctx[1] if ctx else None)
        if key in visiting:
            continue
        visiting.add(key)
        if o[0] == "str":
            hits.append({"text": o[2], "addr": "0x%x" % o[1], "encoding": o[3], "how": "direct"})
        elif o[0] == "param":
            if ctx is not None and ctx[0] == o[1]:
                sites = [(ctx[2], ctx[1])]
            else:
                sites = callers_of(o[1])
            for cfi, site in sites:
                sub = resolve(slice_arg(cfi, site, o[2]), cfi.start, depth - 1, None, visiting)
                for h in sub:
                    h = dict(h)
                    h["how"] = h["how"] if h["how"] != "direct" else "via_param"
                    hits.append(h)
        elif o[0] == "buf":
            for w in buffer_writers(o, found_in):
                hits += resolve_writer(w, depth - 1, visiting)
            if o[1] == "stack":                       # built with immediate stores?
                s = pp_core.string_at(stack_byte_map(finfo(o[2][0])), o[2][1])
                if s:
                    hits.append({"text": s, "addr": "stack:%s%+d" % (hex(o[2][0]), o[2][1]),
                                 "encoding": "stack", "how": "stack_string"})
        # `visiting` is a path stack (prevents cycles), not a global "done" set:
        # the same origin may be reached again on another path / at another depth.
        visiting.discard(key)
    return hits


def resolve_writer(w, depth, visiting):
    hits = []
    if w[0] == "api":
        _, fi, c, name, src_idx = w
        for i in src_idx:
            for h in resolve(slice_arg(fi, c, i), fi.start, depth, None, visiting):
                h = dict(h)
                h["how"] = "via_buffer(%s)" % name if h["how"] == "direct" else h["how"]
                hits.append(h)
    elif w[0] == "decoded":
        _, fi, c, dec = w
        hits.append({"text": dec["text"], "addr": "0x%x" % dec["blob"], "encoding": "xor",
                     "how": "decoded(key=%s)" % dec["key"]})
    elif w[0] == "callee":
        _, fi, c, callee, i = w
        ctx = (callee, c, fi)
        for inner in buffer_writers(("param", callee, i), callee):
            if inner[0] == "api":
                _, cfi, cc, name, src_idx = inner
                for j in src_idx:
                    for h in resolve(slice_arg(cfi, cc, j), cfi.start, depth, ctx, visiting):
                        h = dict(h)
                        if h["how"] in ("direct", "via_param"):      # keep stack_string / decoded labels
                            h["how"] = "via_helper(%s)" % (idc.get_func_name(callee) or hex(callee))
                        hits.append(h)
            else:
                hits += resolve_writer(inner, depth - 1, visiting)
    return hits


# ---------------------------------------------------------------------------
# All strings in the binary (for candidates / decoys)
# ---------------------------------------------------------------------------
ASCII_RE = re.compile(rb"[\x20-\x7e]{4,}")
UTF16_RE = re.compile(rb"(?:[\x20-\x7e]\x00){4,}")


def all_plain_strings():
    out = []
    for s in idautils.Segments():
        seg = ida_segment.getseg(s)
        if seg is None or seg.type == ida_segment.SEG_CODE:
            continue
        data = ida_bytes.get_bytes(seg.start_ea, seg.end_ea - seg.start_ea) or b""
        for m in ASCII_RE.finditer(data):
            out.append((seg.start_ea + m.start(), "ascii", m.group(0).decode("ascii")))
        for m in UTF16_RE.finditer(data):
            out.append((seg.start_ea + m.start(), "utf16", m.group(0).decode("utf-16le")))
    return out


# ---------------------------------------------------------------------------
# Main analysis
# ---------------------------------------------------------------------------
def find_sinks():
    sinks = []
    for fea in idautils.Functions():
        f = ida_funcs.get_func(fea)
        if f is None or (f.flags & ida_funcs.FUNC_THUNK):
            continue
        for ea in idautils.FuncItems(fea):
            if mnem(ea) != "call":
                continue
            name, _ = call_target(ea)                   # cheap look-back first
            if not name and idc.get_operand_type(ea, 0) == idc.o_reg:
                name, _ = call_target(ea, finfo(fea))    # "call reg": ask Lab 4 reaching defs
            if name in pp_core.SINKS:
                sinks.append((fea, ea, name))
    return sinks


def find_reply_checks():
    """Stage 3 (reply learning): every string comparison in the program's own
    code (strstr / lstrcmpA / _strnicmp ...) with the constant strings that
    reach its two string arguments.  These constants are the words the
    sample looks for in the LLM reply (e.g. "RUN_NOTEPAD", "write_file", the
    JSON field pattern "\\"%s\\"" + "action").  explorer/learn_replies.py turns
    them into fake-LLM replies.  Library code (FLIRT FUNC_LIB) is skipped."""
    checks = []
    for fea in idautils.Functions():
        f = ida_funcs.get_func(fea)
        if f is None or (f.flags & (ida_funcs.FUNC_THUNK | ida_funcs.FUNC_LIB)):
            continue
        for ea in idautils.FuncItems(fea):
            if mnem(ea) != "call":
                continue
            name, _ = call_target(ea)
            if not name and idc.get_operand_type(ea, 0) == idc.o_reg:
                name, _ = call_target(ea, finfo(fea))
            if name not in pp_core.COMPARES:
                continue
            kind, n_index = pp_core.COMPARES[name]
            fi = finfo(fea)
            args = []
            for i in (0, 1):
                uniq, seen = [], set()
                for h in resolve(slice_arg(fi, ea, i), fi.start, MAX_DEPTH):
                    if h["text"] not in seen:
                        seen.add(h["text"])
                        uniq.append({"text": h["text"], "how": h["how"]})
                args.append({"index": i, "strings": uniq})
            length = None
            if n_index is not None:
                imms = set(o[1] for o in slice_arg(fi, ea, n_index) if o[0] == "imm")
                length = imms.pop() if len(imms) == 1 else None
            if any(a["strings"] for a in args):
                checks.append({"ea": "0x%x" % ea, "function": fi.name(), "api": name,
                               "kind": kind, "length": length, "args": args})
    return checks


def analyse():
    t0 = time.time()
    sinks_out, reaching = [], []
    sinks = find_sinks()
    log("%d network sink call(s): %s" % (len(sinks), ", ".join(sorted(set(n for _, _, n in sinks)))))

    for fstart, ea, name in sinks:
        fi = finfo(fstart)
        nargs, roles = pp_core.SINKS[name]
        args = []
        for i in range(nargs):
            hits = resolve(slice_arg(fi, ea, i), fi.start, MAX_DEPTH)
            uniq, seen = [], set()
            for h in hits:
                if (h["text"], h["how"]) not in seen:
                    seen.add((h["text"], h["how"]))
                    uniq.append(h)
            for h in uniq:
                if h["text"] not in reaching:
                    reaching.append(h["text"])
            args.append({"index": i, "role": roles.get(i, ""), "strings": uniq})
        sinks_out.append({"ea": "0x%x" % ea, "function": fi.name(), "api": name, "args": args})
        log("  sink %s at 0x%x in %s: %d string(s) reach it"
            % (name, ea, fi.name(), sum(len(a["strings"]) for a in args)))

    # decode every call to every decoder (also those not on a path to a sink)
    decoded = []
    for fea in idautils.Functions():
        f = ida_funcs.get_func(fea)
        if f is None or (f.flags & ida_funcs.FUNC_THUNK) or not list(idautils.CodeRefsTo(fea, 0)):
            continue
        quick_xor = any(mnem(x) == "xor" for x in idautils.FuncItems(fea))
        if not quick_xor:
            continue
        info = decoder_info(fea)
        if info is None:
            continue
        log("decoder candidate %s: %d stack args, %d key source(s)"
            % (idc.get_func_name(fea) or hex(fea), local_nargs(fea), len(info["key_sources"])))
        for cfi, site in callers_of(fea):
            dec = decode_call(cfi, site, info)
            if dec:
                decoded.append({"decoder": idc.get_func_name(fea) or hex(fea), "call": "0x%x" % site,
                                "blob": "0x%x" % dec["blob"], "key": dec["key"], "text": dec["text"]})
    log("%d decoded string(s)" % len(decoded))

    # stack strings anywhere in the program (like FLOSS "stackstrings")
    stack_strings = []
    for fea in idautils.Functions():
        f = ida_funcs.get_func(fea)
        if f is None or (f.flags & ida_funcs.FUNC_THUNK) or not many_byte_stores(fea):
            continue
        for off, s in pp_core.all_stack_strings(stack_byte_map(finfo(fea))):
            stack_strings.append({"function": idc.get_func_name(fea) or hex(fea),
                                  "offset": off, "text": s})
    log("%d stack string(s)" % len(stack_strings))

    # candidates: every interesting string, plain or decoded
    candidates, texts = [], []
    for addr, enc, s in all_plain_strings():
        a = patterns.analyse_string(s)
        if a["keys"] or a["hosts"] or a["paths"] or a["models"] or a["prompt"] or s in reaching:
            candidates.append({"text": s, "addr": "0x%x" % addr, "encoding": enc, "source": "plain"})
            texts.append(s)
    for d in decoded:
        candidates.append({"text": d["text"], "addr": d["blob"], "encoding": "xor", "source": "decoded"})
        texts.append(d["text"])
    for st in stack_strings:
        candidates.append({"text": st["text"], "addr": "%s%+d" % (st["function"], st["offset"]),
                           "encoding": "stack", "source": "stack_string"})
        texts.append(st["text"])
    for c in candidates:
        a = patterns.analyse_string(c["text"])
        c.update({"keys": a["keys"], "hosts": a["hosts"], "paths": a["paths"], "models": a["models"],
                  "prompt": a["prompt"], "reaches_network": c["text"] in reaching})

    summary = pp_core.build_summary(reaching, texts)

    # Stage 3: which words does the sample look for in the reply?
    try:
        reply_checks = find_reply_checks()
    except Exception:                       # never lose the Stage 1 result because of Stage 3
        log("reply checks FAILED (Stage 1 result still written):\n" + traceback.format_exc())
        reply_checks = []
    log("%d reply check(s): %s" % (len(reply_checks), "; ".join(
        "%s(%s)" % (c["api"], ", ".join(s["text"] for a in c["args"] for s in a["strings"]))
        for c in reply_checks)))

    return {
        "sample": os.path.splitext(ida_nalt.get_root_filename())[0],
        "method": "promptprobe",
        "input_sha256": (ida_nalt.retrieve_input_file_sha256() or b"").hex()
        if hasattr(ida_nalt, "retrieve_input_file_sha256") else "",
        "n_functions": len(list(idautils.Functions())),
        "n_functions_analysed": len(_FUNCS),
        "sinks": sinks_out,
        "decoded": decoded,
        "stack_strings": stack_strings,
        "candidates": candidates,
        "summary": summary,
        "reply_checks": reply_checks,
        "lab4_review_items": len(lab4.REVIEW),
        "seconds": round(time.time() - t0, 1),
    }


def main():
    ida_auto.auto_wait()
    out_dir = idc.ARGV[1] if len(idc.ARGV) > 1 else os.path.join(SCRIPT_DIR, "out")
    if not os.path.isdir(out_dir):
        os.makedirs(out_dir)
    created = lab4.create_missing_functions()
    if created:
        log("created %d missing function(s)" % len(created))
    lab4.calibrate_sp()
    load_imports()
    result = analyse()
    path = os.path.join(out_dir, result["sample"] + ".json")
    with open(path, "w") as f:
        json.dump(result, f, indent=2)
    s = result["summary"]
    log("summary: keys_sent=%d decoys=%d hosts=%s models=%s prompts=%d"
        % (len(s["keys_sent"]), len(s["decoys"]), s["hosts"], s["models"], len(s["prompts"])))
    log("wrote " + path)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log("ERROR:\n" + traceback.format_exc())
    finally:
        if not ida_kernwin.is_idaq():          # headless run: close IDA; GUI run: stay open
            ida_pro.qexit(0)

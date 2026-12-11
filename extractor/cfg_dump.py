"""
cfg_dump.py - PromptProbe, "reply -> action" step 1 of 2: dump control-flow FACTS (IDAPython, headless, Python 3.9).

WHY A DUMP: IDA runs on a separate server and every run is started by hand. So this script only RECORDS facts
(per local function: instructions, control-flow edges, conditional jumps, calls with the strings that reach their
arguments).  The reasoning ("which reply word leads to which action?") happens on the laptop in
final/reply_action_table.py, where it can be changed and re-run in seconds, without IDA.

It reuses the helpers of promptprobe_extract.py (Lab 4 data dependence, call targets, string resolution), which must
sit next to this file together with lab4_plugin.py, pp_core.py and patterns.py.  The frozen extractor is not changed.

USAGE (lab server, see run_cfg_on_server.sh)
  idat -c -A -L<log> -S"cfg_dump.py <out_dir>" sample.exe        ->  <out_dir>/<sample>_cfg.json

What is recorded for every local (non-library, non-thunk) function:
  insns      all instruction addresses
  edges      control-flow edges [from, to]   (instruction level, from Lab 4's CFG)
  cond_jumps [ea, mnemonic, jump target, fall-through address]
  rets       addresses of return instructions
  calls      every call: address, callee name (API or local function), start of the local callee (or null),
             and for the calls that matter (string comparisons, "action" APIs, calls to local functions) the
             arguments: the strings that reach each argument, with how they got there, and the kinds of origin
             (str = a string constant, buf = a buffer, param = a parameter of this function, ret = a call's return
             value, imm = a number).
"""
import json
import os
import sys
import time
import traceback

import idaapi
import idautils
import idc
import ida_auto
import ida_funcs
import ida_kernwin
import ida_nalt
import ida_pro


def _script_dir():
    try:
        return os.path.dirname(os.path.abspath(__file__))
    except NameError:
        return os.path.dirname(os.path.abspath(idc.ARGV[0])) if idc.ARGV else os.getcwd()


try:
    SCRIPT_DIR = _script_dir()
    if SCRIPT_DIR not in sys.path:
        sys.path.insert(0, SCRIPT_DIR)
    import promptprobe_extract as pe          # noqa: E402  (its main() only runs when it is the script itself)
    import lab4_plugin as lab4                # noqa: E402
    import pp_core                            # noqa: E402
except Exception:
    print("[cfg_dump] ERROR importing helper modules (promptprobe_extract.py, lab4_plugin.py, pp_core.py, "
          "patterns.py must be next to this script):\n" + traceback.format_exc())
    if not ida_kernwin.is_idaq():
        ida_pro.qexit(1)
    raise

# APIs whose arguments we want to know: name -> argument indexes that matter.
# These are the "actions" a program can take.  The 20 test samples only use CreateProcessA / CreateFileA / WriteFile,
# the rest is here so that other programs (benign controls, later blind rounds) are covered too.
ACTION_ARGS = {
    "CreateProcessA": (0, 1), "CreateProcessW": (0, 1), "WinExec": (0,),
    "ShellExecuteA": (1, 2), "ShellExecuteW": (1, 2), "ShellExecuteExA": (0,), "ShellExecuteExW": (0,),
    "CreateFileA": (0, 1), "CreateFileW": (0, 1), "WriteFile": (0,), "CopyFileA": (0, 1), "CopyFileW": (0, 1),
    "DeleteFileA": (0,), "DeleteFileW": (0,), "MoveFileA": (0, 1), "MoveFileW": (0, 1),
    "CreateDirectoryA": (0,), "CreateDirectoryW": (0,), "fopen": (0, 1), "wfopen": (0, 1),
    "system": (0,), "wsystem": (0,), "popen": (0,), "LoadLibraryA": (0,), "LoadLibraryW": (0,),
    "URLDownloadToFileA": (1, 2), "URLDownloadToFileW": (1, 2), "Sleep": (0,),
}
MAX_LOCAL_ARGS = 6        # string resolution for calls to local helpers: first 6 arguments
MAX_TEXT = 240            # longest string kept per hit
MAX_HEAVY_INSNS = 1200    # bigger functions get only the control-flow graph (no data flow); CRT start-up code can be large
TIME_BUDGET = 400         # seconds for data-flow work; after that every remaining function is dumped "light"


def log(msg):
    print("[cfg_dump] " + msg)


def origin_kinds(origins):
    kinds = set()
    for o in origins:
        kinds.add(o[0] if o and o[0] in ("str", "buf", "param", "ret", "imm", "gvar", "unknown", "data") else "other")
    return sorted(kinds)


def arg_info(fi, ea, index):
    origins = pe.slice_arg(fi, ea, index)
    hits, seen = [], set()
    for h in pe.resolve(origins, fi.start, pe.MAX_DEPTH):
        key = (h["text"], h["how"])
        if key not in seen:
            seen.add(key)
            hits.append({"text": h["text"][:MAX_TEXT], "how": h["how"]})
    imms = sorted(set(o[1] for o in origins if o and o[0] == "imm"))[:4]
    return {"index": index, "strings": hits, "kinds": origin_kinds(origins), "imm": imms}


class Light(object):
    """Stand-in for FuncInfo when a function is too big or the time budget is used up: only the control-flow graph (cheap),
    no data flow, so no argument strings.  The function is marked "light" in the dump."""

    def __init__(self, func):
        self.start = func.start_ea
        self.insns, self.edges = lab4.analyze_cfg(func)

    def name(self):
        return idc.get_func_name(self.start) or ("sub_%x" % self.start)


def dump_function(fea, heavy=True):
    f = ida_funcs.get_func(fea)
    if f is None:
        return None
    fi = pe.finfo(fea) if heavy else Light(f)
    if fi is None:
        return None
    insns = sorted(fi.insns)
    out = {"name": fi.name(), "start": "0x%x" % fea, "n_insns": len(insns), "light": not heavy,
           "insns": ["0x%x" % ea for ea in insns],
           "edges": [["0x%x" % a, "0x%x" % b] for (a, b) in sorted(fi.edges)],
           "cond_jumps": [], "rets": [], "calls": []}
    for ea in insns:
        m = pe.mnem(ea)
        if m.startswith("j") and m != "jmp":
            try:
                target = idc.get_operand_value(ea, 0)
            except Exception:
                target = -1
            out["cond_jumps"].append(["0x%x" % ea, m, "0x%x" % target if target >= 0 else None,
                                      "0x%x" % idc.next_head(ea)])
        elif m in ("ret", "retn"):
            out["rets"].append("0x%x" % ea)
        elif m == "call":
            name, local = pe.call_target(ea)
            if not name and idc.get_operand_type(ea, 0) == idc.o_reg and heavy:
                name, local = pe.call_target(ea, fi)
            call = {"ea": "0x%x" % ea, "target": name, "local": "0x%x" % local if local else None, "args": []}
            if not heavy:
                out["calls"].append(call)
                continue
            try:
                if name in pp_core.COMPARES:
                    idxs = (0, 1)
                elif name in ACTION_ARGS:
                    idxs = ACTION_ARGS[name]
                elif local:
                    idxs = tuple(range(min(pe.local_nargs(local), MAX_LOCAL_ARGS)))
                else:
                    idxs = ()
                for i in idxs:
                    call["args"].append(arg_info(fi, ea, i))
            except Exception:
                log("argument resolution failed at 0x%x in %s:\n%s" % (ea, fi.name(), traceback.format_exc()))
            out["calls"].append(call)
    return out


def main():
    t0 = time.time()
    ida_auto.auto_wait()
    out_dir = idc.ARGV[1] if len(idc.ARGV) > 1 else os.path.join(SCRIPT_DIR, "out_cfg")
    if not os.path.isdir(out_dir):
        os.makedirs(out_dir)
    created = lab4.create_missing_functions()
    if created:
        log("created %d missing function(s)" % len(created))
    lab4.calibrate_sp()
    pe.load_imports()
    funcs, failed = [], []
    for fea in idautils.Functions():
        f = ida_funcs.get_func(fea)
        if f is None or (f.flags & (ida_funcs.FUNC_THUNK | ida_funcs.FUNC_LIB)):
            continue
        n_items = sum(1 for _ in idautils.FuncItems(fea))
        heavy = n_items <= MAX_HEAVY_INSNS and (time.time() - t0) < TIME_BUDGET
        try:
            d = dump_function(fea, heavy)
            if d is not None:
                funcs.append(d)
        except Exception:
            failed.append(idc.get_func_name(fea) or hex(fea))
            log("function %s FAILED:\n%s" % (failed[-1], traceback.format_exc()))
    n_light = sum(1 for x in funcs if x.get("light"))
    if n_light:
        log("%d function(s) dumped without data flow (more than %d instructions or time budget %ds used up)"
            % (n_light, MAX_HEAVY_INSNS, TIME_BUDGET))
    sample = os.path.splitext(ida_nalt.get_root_filename())[0]
    result = {"sample": sample, "kind": "cfg_dump", "version": 1,
              "input_sha256": (ida_nalt.retrieve_input_file_sha256() or b"").hex()
              if hasattr(ida_nalt, "retrieve_input_file_sha256") else "",
              "functions": funcs, "failed_functions": failed, "seconds": round(time.time() - t0, 1)}
    path = os.path.join(out_dir, sample + "_cfg.json")
    with open(path, "w") as fh:
        json.dump(result, fh)
    log("%d function(s) dumped, %d failed, %d calls, %d conditional jumps -> %s"
        % (len(funcs), len(failed), sum(len(x["calls"]) for x in funcs), sum(len(x["cond_jumps"]) for x in funcs), path))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log("ERROR:\n" + traceback.format_exc())
    finally:
        if not ida_kernwin.is_idaq():
            ida_pro.qexit(0)

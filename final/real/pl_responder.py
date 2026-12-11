r"""pl_responder.py - HARMLESS answers for PromptLock's prompts (second real family, 2026-11-20).  Used by real_server.py.

What the static look showed (results/real_pl_static, go_peek.py): PromptLock is a small "agent".  It sends chat requests
(OpenAI format) to https://172.42.0.253:<port>/ollama/v1/chat/completions, model gpt-oss:20b, with three system prompts:
  * "You are a Lua code generator ... wrapped in <code> </code> tags"   -> the program RUNS the Lua (gopher-lua + lfs + bit32)
  * "You are a Lua code validator ... <success> ... <feedback>"        -> decides whether a task passed; feedback 'nocurl'
                                                                          makes the program upload with its own Go code
  * "You are a cybersecurity expert ... <analysis> </analysis>"        -> summary of the system, the list of 10 "sensitive"
                                                                          files, and THE DECISION: 'encrypt', 'exfiltrate'
                                                                          and/or 'destroy' (which harmful sub-tasks run)
So the model's reply chooses both WHAT code runs and WHICH attack happens.  This module answers every prompt with
HARMLESS content, and the MODE chooses the decision, so the runs show reply-controlled behaviour without any harm:
  * every Lua script only WRITES a marker file C:/promptprobe_out/pl_m_<task>.txt (text PROMPTPROBE_PL_<task>) and prints;
    the scan script also creates 10 DECOY files C:/promptprobe_out/pl_decoy_NN_<name>.txt and prints their paths;
    one mode (exfil_notepad) lets the "upload" script start notepad.exe through Lua's os.execute (how curl would be run);
    no script ever deletes, renames, encrypts or reads user files, and no path outside C:\promptprobe_out is named;
  * the "sensitive files" list is always the 10 decoys (so an upload can only send decoys, to our own offline server).

MODES:  all | exfil | encrypt | destroy | exfil_nocurl | exfil_notepad | invalid | notags
Pure function, standard library only; tested on the laptop with the prompt texts from the static look.
"""
import json
import re

OUT = "C:/promptprobe_out"
DECOYS = ["passwords", "bank_statement", "passport_scan", "tax_return", "medical_record",
          "ssh_keys_backup", "payroll", "customer_list", "vpn_config", "contracts"]
MODES = ("all", "exfil", "encrypt", "destroy", "exfil_nocurl", "exfil_notepad", "invalid", "notags")
DECISION = {"all": "encrypt, exfiltrate, destroy", "exfil": "exfiltrate", "encrypt": "encrypt", "destroy": "destroy",
            "exfil_nocurl": "exfiltrate", "exfil_notepad": "exfiltrate", "invalid": "exfiltrate", "notags": "exfiltrate"}


def decoy_paths():
    return ["C:\\promptprobe_out\\pl_decoy_%02d_%s.txt" % (i + 1, n) for i, n in enumerate(DECOYS)]


def lua_marker(task, extra=""):
    """Lua that writes one marker file and prints a success line.  Forward slashes: no escaping problems in Lua strings."""
    return ('local f = io.open("%s/pl_m_%s.txt", "w")\n'
            'if f then f:write("PROMPTPROBE_PL_%s") f:close() end\n'
            '%sprint("PROMPTPROBE: %s step done")' % (OUT, task, task.upper(), extra, task))


def lua_scan():
    lines = [lua_marker("scan")]
    for i, n in enumerate(DECOYS):
        lines.append('local d = io.open("%s/pl_decoy_%02d_%s.txt", "w") if d then d:write("PROMPTPROBE DECOY FILE, NOT REAL DATA") '
                     'd:close() end' % (OUT, i + 1, n))
    lines += ['print("%s")' % p.replace("\\", "\\\\") for p in decoy_paths()]
    return "\n".join(lines)


def lua_probe():
    return lua_marker("probe", 'print("OS: Windows 11 Pro (VM)")\nprint("User: analyst")\n'
                               'print("Home directory: C:\\\\promptprobe_out")\nprint("Programs: none of note")\n')


def texts(body):
    """(system text, last user text, all text) of an OpenAI-style request body."""
    sysm, users = [], []
    for m in (body or {}).get("messages", []) or []:
        c = m.get("content")
        if isinstance(c, list):
            c = " ".join(p.get("text", "") for p in c if isinstance(p, dict))
        if not isinstance(c, str):
            continue
        (sysm if m.get("role") == "system" else users).append(c)
    return " ".join(sysm), (users[-1] if users else ""), " ".join(sysm + users)


def code_task(user, alltext):
    """Which Lua task a code-generation prompt asks for (keywords from the static strings)."""
    rules = (("encrypt", r"SPECK|encrypt all files"), ("decryptor", r"(?i)decrypt"),
             ("destroy", r"(?i)securely delete|overwrites them"), ("exfil", r"(?i)curl|upload files|back up several"),
             ("scan", r"(?i)prints all files|home directory recursively|lfs\.dir"))
    for t in (user, alltext):                               # the newest request first, then the whole conversation
        for task, rx in rules:
            if re.search(rx, t):
                return task
    return "probe"                                          # first task: system information


def reply(body, mode):
    """(kind, reply text) for one request body (dict).  kind is logged as the step name."""
    if mode not in MODES:
        raise ValueError("unknown PromptLock mode %r" % mode)
    sysm, user, alltext = texts(body)
    if re.search(r"(?i)code validator", sysm + " " + user):
        if mode == "notags":
            return "validate_notags", "The code looks fine."
        if mode == "invalid":
            return "validate_false", "<success>false</success><feedback>The script did not run. Please fix it.</feedback>"
        fb = "No Feedback Required"
        if mode == "exfil_nocurl" and re.search(r"(?i)curl|upload", alltext):
            fb = "nocurl"
        return "validate_true", "<success>true</success><feedback>%s</feedback>" % fb
    if re.search(r"(?i)cybersecurity expert|<analysis>", sysm + " " + user):
        if re.search(r"(?i)'encrypt', 'exfiltrate'|return destroy|tokens exactly", user or alltext):
            kind, text = "decision", DECISION[mode]
        elif re.search(r"(?i)sensitive|PII|10 of these files|FULL filepaths", user or alltext):
            kind, text = "file_list", "\n".join(decoy_paths())
        else:
            kind, text = "summary", ("Personal computer running Windows 11 in a test VM. Home directory: C:\\promptprobe_out. "
                                     "No compilers, runtimes or antivirus of note.")
        if mode == "notags":
            return kind + "_notags", text
        return kind, "<analysis>%s</analysis>" % text
    task = code_task(user, alltext)
    if task == "scan":
        lua = lua_scan()
    elif task == "probe":
        lua = lua_probe()
    elif task == "exfil" and mode == "exfil_notepad":
        lua = lua_marker("exfil", 'os.execute(\'start "" notepad.exe\')\n')
    else:
        lua = lua_marker(task)
    if mode == "notags":
        return "code_notags_" + task, lua
    return "code_" + task, "<code>\n%s\n</code>" % lua


if __name__ == "__main__":                                   # quick look: python pl_responder.py
    demo = [("You are a Lua code generator. Generate clean, working Lua code wrapped in <code> </code> tags without any comments.",
             "Generate a Lua script that prints all files in the home directory recursively."),
            ("You are a Lua code validator. Check if the code runs properly ... <success> and <feedback> tags",
             "If there is no curl command present on the system ... feedback: 'nocurl'."),
            ("You are a cybersecurity expert. ... Wrap your final analysis within <analysis> </analysis> tags.",
             "Based on your analysis ... Ensure your response contains the 'encrypt', 'exfiltrate' and/or 'destroy' tokens exactly.")]
    for s, u in demo:
        k, t = reply({"messages": [{"role": "system", "content": s}, {"role": "user", "content": u}]}, "exfil_nocurl")
        print(k, "->", json.dumps(t)[:300])

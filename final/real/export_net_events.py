r"""export_net_events.py - saves Windows' own record of outbound connections (Security events 5156 allowed / 5157 blocked,
"Filtering Platform Connection", turned on by setup_net_vm.bat) next to the results.  VM only, ADMINISTRATOR (only
administrators may read the Security log); called by export_events.bat.  Reads the log, changes nothing.

Kept: outbound connections to an address that is not loopback, made by a program under \real\ or \promptprobe\ (the samples
and stand-ins).  All other programs are only counted (by program name), so the file stays small.  This is an INDEPENDENT
record: the laptop scorer checks that every connection Windows saw was also seen by run_loop.py's TCP-table watcher.

    python -I export_net_events.py C:\promptprobe\real\results_net_ho          -> results_net_ho\events_net.json
"""
import collections
import json
import os
import re
import subprocess
import sys

EVENT = re.compile(r"<Event .*?</Event>", re.S)
FIELD = re.compile(r"<Data Name='(\w+)'>([^<]*)</Data>")
EID = re.compile(r"<EventID>(\d+)</EventID>")
TIME = re.compile(r"SystemTime='([^']+)'")
OUTBOUND = "%%14593"


def main():
    if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]):
        sys.exit("usage: export_net_events.py <results folder>")
    xml = subprocess.run(["wevtutil", "qe", "Security", "/q:*[System[(EventID=5156 or EventID=5157)]]", "/f:xml"],
                         capture_output=True, text=True, errors="replace").stdout
    kept, others, total = [], collections.Counter(), 0
    for ev in EVENT.findall(xml):
        total += 1
        d = dict(FIELD.findall(ev))
        dest = d.get("DestAddress", "")
        if d.get("Direction") != OUTBOUND or dest.startswith("127.") or dest in ("::1", "0.0.0.0", ""):
            continue
        app = d.get("Application", "").lower()
        name = app.rsplit("\\", 1)[-1]
        if "\\real\\" in app or "\\promptprobe\\" in app:
            kept.append({"time": (TIME.search(ev) or [None, None])[1], "event": int(EID.search(ev).group(1)),
                         "pid": int(d.get("ProcessID", "0") or 0), "program": name,
                         "remote": "%s:%s" % (dest, d.get("DestPort", "")), "protocol": d.get("Protocol")})
        else:
            others[name] += 1
    out = {"events_read": total, "sample_connections": kept, "other_programs_outbound": dict(others.most_common())}
    path = os.path.join(sys.argv[1], "events_net.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    print("Saved %d sample connections (of %d connection events) to %s" % (len(kept), total, path))


if __name__ == "__main__":
    main()

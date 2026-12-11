r"""vm_pipeline.py - ONE COMMAND for a whole VM session, run on the LAPTOP (2026-12-10; slide comment 1: "what tooling would make
this an automated pipeline?").

Before, every VM session had ~10 hand steps (revert, copy the bundle in, unzip, start the admin helper, run the session
script, export the events as admin, copy the results out, revert).  This script does all of them through VMware's vmrun,
which talks to the VM through the HYPERVISOR (VMware Tools), not through the network: the VM's network adapter stays
disconnected and no shared folder is used.

  1. revert to the snapshot "before pipeline" (= "before net" + setup_pipeline_vm.bat) and start the VM
  2. copy dist/promptprobe_real.zip in and unzip it to C:\promptprobe
  3. start the scheduled task PromptProbeHelper (net_helper.py with admin rights) and wait for its heartbeat
  4. run the session script (e.g. final\net_round9.bat) as the normal user `analyst` (samples never get admin rights)
  5. start the scheduled task PromptProbeExport for the session's results folder and wait until it is done
  6. zip the results folder IN the VM, copy the zip out, and on the laptop accept it only if every file in it is a
     text result (.jsonl .json .md .xml .txt); then unzip into results/<name> and run the clear-text key check
  7. revert to "before pipeline" again (everything the samples did is gone)

SAFETY: nothing is ever executed on the laptop except vmrun; only the bundle goes in and only a results zip of text files
comes out (anything else -> refused, nothing extracted).  Only the sessions in SESSIONS can be run (stand-ins; real-sample
sessions need --allow-real and are listed separately).  The VM's passwords are read from a private file outside the
repository (~/.promptprobe_vm.json) and never printed.

    python final/vm_pipeline.py --session net_round9 --out round9_pipeline
"""
import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CFG = os.path.join(os.path.expanduser("~"), ".promptprobe_vm.json")
SNAPSHOT = "before pipeline"
# session script (in final\) -> results folder it writes in the VM (under C:\promptprobe\real)
SESSIONS = {"net_round9": "results_round9", "net_round8v2": "results_round8v2", "model_demo": "results_model_demo",
            "net_round67": "results_net_r67", "net_round8": "results_round8"}
REAL_SESSIONS = {}                                        # none by default: real samples only with a person watching
TEXT = (".jsonl", ".json", ".md", ".xml", ".txt")


def log(msg):
    print("[%s] %s" % (datetime.datetime.now().strftime("%H:%M:%S"), msg), flush=True)


class VM:
    def __init__(self, cfg):
        self.c = cfg

    def run(self, *args, guest=False, check=True, timeout=600):
        cmd = [self.c["vmrun"], "-T", "ws", "-vp", self.c["vm_password"]]
        if guest:
            cmd += ["-gu", self.c["guest_user"], "-gp", self.c["guest_password"]]
        cmd += [args[0], self.c["vmx"]] + list(args[1:])
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            # never let the exception print the command line: it contains the passwords
            raise RuntimeError("vmrun %s timed out after %d s (a dialog in the VMware window?)" % (args[0], timeout)) from None
        out = (p.stdout + p.stderr).strip()
        for secret in (self.c["vm_password"], self.c["guest_password"]):
            out = out.replace(secret, "***")
        if check and (p.returncode != 0 or out.startswith("Error")):
            raise RuntimeError("vmrun %s failed: %s" % (args[0], out))
        return out

    def running(self):
        out = subprocess.run([self.c["vmrun"], "-T", "ws", "list"], capture_output=True, text=True, timeout=60).stdout
        return self.c["vmx"].lower() in out.lower()

    def guest(self, program, args="", timeout=600, interactive=False):
        extra = ["-interactive"] if interactive else []
        return self.run("runProgramInGuest", *extra, program, args, guest=True, timeout=timeout)

    def exists(self, path):
        out = self.run("fileExistsInGuest", path, guest=True, check=False)
        return "The file exists" in out

    def wait_file(self, path, seconds, what):
        t0 = time.time()
        while time.time() - t0 < seconds:
            if self.exists(path):
                return
            time.sleep(3)
        raise RuntimeError("timed out waiting for %s (%s)" % (what, path))


def main():
    ap = argparse.ArgumentParser(description="one-command VM session (laptop side, vmrun)")
    ap.add_argument("--session", required=True, help="session script in final\\ without .bat, e.g. net_round9")
    ap.add_argument("--out", required=True, help="name of the results folder on the laptop, under results/")
    ap.add_argument("--allow-real", action="store_true", help="(not used yet) real-sample sessions")
    ap.add_argument("--keep", action="store_true", help="do not revert at the end (to look inside the VM)")
    args = ap.parse_args()
    if args.session not in SESSIONS and not (args.allow_real and args.session in REAL_SESSIONS):
        sys.exit("unknown or not allowed session %s; allowed: %s" % (args.session, ", ".join(SESSIONS)))
    folder = SESSIONS.get(args.session) or REAL_SESSIONS[args.session]
    dest = os.path.join(ROOT, "results", args.out)
    if os.path.exists(dest):
        sys.exit("results/%s exists already; choose another --out" % args.out)
    bundle = os.path.join(ROOT, "dist", "promptprobe_real.zip")
    with open(CFG, encoding="utf-8") as f:
        vm = VM(json.load(f))
    t_start = time.time()

    log("1. revert to '%s' and start the VM" % SNAPSHOT)
    vm.run("revertToSnapshot", SNAPSHOT)
    if not vm.running():
        vm.run("start", "gui", timeout=180)
    t0 = time.time()
    while "running" not in vm.run("checkToolsState", check=False):
        if time.time() - t0 > 300:
            raise RuntimeError("VMware Tools did not start")
        time.sleep(5)
    time.sleep(10)
    log("2. copy the bundle in and unzip it")
    vm.run("copyFileFromHostToGuest", bundle, r"C:\promptprobe\bundle.zip", guest=True, timeout=900)
    # through cmd with the PowerShell command in quotes (handing the arguments to powershell.exe directly failed)
    vm.guest(r"C:\Windows\System32\cmd.exe", r'/c powershell -NoProfile -Command "Expand-Archive -Force '
             r'C:\promptprobe\bundle.zip C:\promptprobe" > C:\promptprobe\unzip_log.txt 2>&1', timeout=900)
    log("3. start the admin helper (scheduled task) and wait for its heartbeat")
    vm.guest(r"C:\Windows\System32\cmd.exe", r"/c del /q C:\promptprobe_net\helper_alive.txt 2>nul")
    vm.guest(r"C:\Windows\System32\schtasks.exe", "/run /tn PromptProbeHelper")
    vm.wait_file(r"C:\promptprobe_net\helper_alive.txt", 120, "the helper's heartbeat")
    log("4. run the session %s.bat as the normal user (this takes a while)" % args.session)
    vm.guest(r"C:\Windows\System32\cmd.exe",
             r"/c C:\promptprobe\real\final\%s.bat > C:\promptprobe\real\pipeline_session_log.txt 2>&1" % args.session,
             timeout=4 * 3600, interactive=True)
    log("5. export the Windows event records (scheduled task with admin rights)")
    vm.guest(r"C:\Windows\System32\cmd.exe", r"/c echo %s> C:\promptprobe_net\export_target.txt" % folder)
    vm.guest(r"C:\Windows\System32\schtasks.exe", "/run /tn PromptProbeExport")
    vm.wait_file(r"C:\promptprobe_net\export_done.txt", 600, "the event export")
    vm.guest(r"C:\Windows\System32\cmd.exe",
             r"/c copy /y C:\promptprobe\real\pipeline_session_log.txt C:\promptprobe\real\%s\ & "
             r"copy /y C:\promptprobe_net\export_log.txt C:\promptprobe\real\%s\ " % (folder, folder))
    log("6. zip the results in the VM, copy the zip out, check it on the laptop")
    vm.guest(r"C:\Windows\System32\cmd.exe", r'/c powershell -NoProfile -Command "Compress-Archive -Force -Path '
             r'C:\promptprobe\real\%s\* -DestinationPath C:\promptprobe\%s.zip" > C:\promptprobe\zip_log.txt 2>&1'
             % (folder, folder), timeout=900)
    tmp = tempfile.mkdtemp(prefix="pp_pipe_")
    zpath = os.path.join(tmp, folder + ".zip")
    vm.run("copyFileFromGuestToHost", r"C:\promptprobe\%s.zip" % folder, zpath, guest=True, timeout=900)
    with zipfile.ZipFile(zpath) as z:
        names = z.namelist()
        bad = [n for n in names if not n.endswith("/") and not n.lower().endswith(TEXT)]
        if bad or any(".." in n or n.startswith(("/", "\\")) for n in names):
            raise RuntimeError("REFUSED the results zip: unexpected entries %s" % bad[:5])
        z.extractall(dest)
    shutil.rmtree(tmp, ignore_errors=True)
    for d in sorted(os.listdir(dest)):
        if os.path.isdir(os.path.join(dest, d)):
            subprocess.run([sys.executable, "-I", os.path.join(ROOT, "final", "real", "redact.py"), os.path.join(dest, d)])
    log("   %d files -> results/%s" % (len(names), args.out))
    if not args.keep:
        log("7. revert to '%s'" % SNAPSHOT)
        vm.run("revertToSnapshot", SNAPSHOT)
    log("done in %.0f minutes" % ((time.time() - t_start) / 60))


if __name__ == "__main__":
    main()

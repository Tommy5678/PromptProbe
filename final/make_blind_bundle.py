"""Packs the BLIND-sample VM session into ONE zip.  Runs on the LAPTOP.

Zip paths start with "blind/", so extracting into C:\\promptprobe in the VM gives C:\\promptprobe\\blind\\...
(that folder is already a Defender exclusion from the midpoint VM setup, and the midpoint files stay untouched).

Contents
  blind\\server\\   fake_llm.py (tool-frozen-v2), ca.crt, server.crt, server.key, replies\\*.txt
  blind\\vm\\run_all.py
  blind\\samples\\bin\\S11.exe ... S15.exe      (harmless synthetic samples, from samples\\blind\\bin)
  blind\\explorer\\learned_blind_v1\\, learned_blind_v2\\    (replies learned from the binaries, no answer sheet)
  blind\\run_session1.bat                        (runs the three steps)
NOT included: the answer sheet, samples\\real, anything from results\\.

Output: dist\\promptprobe_blind_vm.zip
"""
import glob
import hashlib
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FILES = {   # zip path (after "blind/") -> source relative to ROOT
    "server/fake_llm.py": "server/fake_llm.py",
    "server/ca.crt": "server/ca.crt",
    "server/server.crt": "server/server.crt",
    "server/server.key": "server/server.key",
    "vm/run_all.py": "vm/run_all.py",
    "run_session1.bat": "final/blind_session1.bat",
}
for s in ("S11", "S12", "S13", "S14", "S15"):
    FILES["samples/bin/%s.exe" % s] = "samples/blind/bin/%s.exe" % s
for p in sorted(glob.glob(os.path.join(ROOT, "server", "replies", "*.txt"))):
    FILES["server/replies/" + os.path.basename(p)] = "server/replies/" + os.path.basename(p)
for v in (1, 2):
    for s in ("S11", "S12", "S13", "S14", "S15"):
        FILES["explorer/learned_blind_v%d/%s.json" % (v, s)] = "explorer/learned_blind_v%d/%s.json" % (v, s)


def session2_files():
    """Session 2 = v3 replies on S11-S13: own folder blind2, so session 1 files are never overwritten."""
    f = {k: v for k, v in FILES.items()
         if k.startswith(("server/", "vm/")) and not k.startswith("server/replies/s")}
    f["run_session2.bat"] = "final/blind_session2.bat"
    for s in ("S11", "S12", "S13"):
        f["samples/bin/%s.exe" % s] = "samples/blind/bin/%s.exe" % s
        f["explorer/learned_blind_v3/%s.json" % s] = "explorer/learned_blind_v3/%s.json" % s
    return f


def main():
    global FILES
    prefix, outname = "blind/", "promptprobe_blind_vm.zip"
    if "--session2" in sys.argv:
        FILES, prefix, outname = session2_files(), "blind2/", "promptprobe_blind_vm_s2.zip"
    missing = [src for src in FILES.values() if not os.path.exists(os.path.join(ROOT, src))]
    if missing:
        raise SystemExit("missing: " + ", ".join(missing))
    bad = [src for src in FILES.values() if "samples/real" in src or "answer" in src.lower() or src.startswith("results")]
    if bad:
        raise SystemExit("refusing to bundle: " + ", ".join(bad))
    os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
    out = os.path.join(ROOT, "dist", outname)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for dst, src in FILES.items():
            if dst.endswith(".bat"):       # cmd.exe wants Windows line endings
                with open(os.path.join(ROOT, src), "rb") as f:
                    data = f.read().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
                z.writestr(prefix + dst, data)
            else:
                z.write(os.path.join(ROOT, src), prefix + dst)
    print("wrote %s (%d files)" % (os.path.relpath(out, ROOT), len(FILES)))
    for dst, src in FILES.items():
        if dst.endswith(".exe"):
            with open(os.path.join(ROOT, src), "rb") as f:
                print("  %-28s sha256 %s" % (dst, hashlib.sha256(f.read()).hexdigest()[:16]))
    print("  + %d other files (server, run_all, replies, learned replies, run_session1.bat)"
          % sum(not d.endswith(".exe") for d in FILES))


if __name__ == "__main__":
    main()

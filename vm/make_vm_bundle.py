"""
make_vm_bundle.py - packs everything the VM needs into ONE zip file, so only
one file has to be copied into the VM.  Runs on the LAPTOP.

Contents (paths inside the zip = paths under C:\\promptprobe\\ in the VM):
  server\\fake_llm.py, server\\ca.crt, server\\server.crt, server\\server.key,
  server\\setup_vm.bat, server\\replies\\*
  vm\\run_all.py
  samples\\bin\\S*.exe, samples\\ground_truth.json

Output: dist\\promptprobe_vm.zip   (dist\\ is git-ignored)

The zip contains the harmless synthetic samples only - never anything from
samples\\real\\.
"""
import glob
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FILES = [
    "server/fake_llm.py", "server/ca.crt", "server/server.crt", "server/server.key",
    "server/setup_vm.bat", "vm/run_all.py", "samples/ground_truth.json",
]
GLOBS = ["server/replies/*.txt", "samples/bin/S*.exe", "explorer/learned/*.json", "explorer/learned_v2/*.json"]


def main():
    files = list(FILES)
    for g in GLOBS:
        files += sorted(os.path.relpath(p, ROOT).replace("\\", "/") for p in glob.glob(os.path.join(ROOT, g)))
    missing = [f for f in files if not os.path.exists(os.path.join(ROOT, f))]
    if missing:
        raise SystemExit("missing (run samples\\build.bat / server\\make_certs.py first): " + ", ".join(missing))
    if any("samples/real" in f for f in files):
        raise SystemExit("refusing to bundle anything from samples/real")
    os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
    out = os.path.join(ROOT, "dist", "promptprobe_vm.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(os.path.join(ROOT, f), f)       # zip paths use "/", Windows extracts them fine
    print("wrote %s (%d files):" % (os.path.relpath(out, ROOT), len(files)))
    for f in files:
        print("  ", f)


if __name__ == "__main__":
    main()

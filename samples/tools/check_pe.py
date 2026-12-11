"""
Checks that every samples/bin/*.exe is a 32-bit x86 PE file, WITHOUT running it.

It only reads bytes from the file header:
  - "MZ" at offset 0                      -> DOS header present
  - 4-byte offset at 0x3C                 -> where the PE header starts
  - "PE\\0\\0" at that offset             -> PE signature
  - 2-byte Machine field right after it   -> 0x014C means Intel 386 (32-bit x86)

Also prints the file size and SHA-256 (useful for the slides / PROGRESS.md).

Usage:  python samples/tools/check_pe.py
"""
import glob
import hashlib
import os
import struct

BIN_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bin")
MACHINES = {0x014C: "x86 (32-bit)", 0x8664: "x64 (64-bit)", 0xAA64: "ARM64"}


def check(path):
    with open(path, "rb") as f:
        data = f.read()
    if data[:2] != b"MZ":
        return "not a PE file (no MZ)"
    pe_off = struct.unpack_from("<I", data, 0x3C)[0]
    if data[pe_off:pe_off + 4] != b"PE\0\0":
        return "not a PE file (no PE signature)"
    machine = struct.unpack_from("<H", data, pe_off + 4)[0]
    return MACHINES.get(machine, "unknown machine 0x%04X" % machine)


if __name__ == "__main__":
    files = sorted(glob.glob(os.path.join(BIN_DIR, "*.exe")))
    if not files:
        print("No .exe files in", os.path.normpath(BIN_DIR))
    all_ok = True
    for p in files:
        kind = check(p)
        sha = hashlib.sha256(open(p, "rb").read()).hexdigest()
        print("%-8s %-14s %8d bytes  sha256=%s" % (os.path.basename(p), kind, os.path.getsize(p), sha))
        all_ok &= kind == "x86 (32-bit)"
    print("ALL 32-bit" if files and all_ok else "PROBLEM: not all files are 32-bit")

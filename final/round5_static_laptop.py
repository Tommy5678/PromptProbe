"""Round 5, static baselines on the laptop (nothing is executed): strings + regex, YARA key rules, on every round 5 file.

Targets: bin/S31.exe S32.exe B16.exe (PyInstaller), bin/S33.exe B17.exe (.NET), bin/S34.ps1 (the script text; the launcher S34.exe
is ours and holds nothing of the program), bin_O0/S35.exe, bin_O2/S35.exe.  FLOSS runs separately (its own venv) and
final/pyi_strings.py separately (the PyInstaller venv).  Output:
  results/static_round5/strings/<ID>[_O2].json   results/static_round5/yara/<ID>[_O2].json

    python final/round5_static_laptop.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "extractor"))
import baseline_strings as bs                 # noqa: E402  (frozen strings + regex baseline)
from baselines_yara_floss import yara_keys    # noqa: E402  (same YARA rules as the other rounds)

S5 = os.path.join(ROOT, "samples", "round5")
TARGETS = [("S31", "bin/S31.exe"), ("S32", "bin/S32.exe"), ("B16", "bin/B16.exe"), ("S33", "bin/S33.exe"), ("B17", "bin/B17.exe"),
           ("S34", "bin/S34.ps1"), ("S35", "bin_O0/S35.exe"), ("S35_O2", "bin_O2/S35.exe")]


def main():
    for kind in ("strings", "yara"):
        os.makedirs(os.path.join(ROOT, "results", "static_round5", kind), exist_ok=True)
    for sid, rel in TARGETS:
        path = os.path.join(S5, *rel.split("/"))
        s = bs.analyse(path)["summary"]
        y = yara_keys(path)
        for kind, d in (("strings", s), ("yara", y)):
            with open(os.path.join(ROOT, "results", "static_round5", kind, sid + ".json"), "w", encoding="utf-8") as f:
                json.dump({"sample": sid, "file": rel, "method": kind, "summary": d}, f, indent=2, ensure_ascii=False)
        print("%-7s strings: %d keys, %d prompts | yara: %d keys" % (sid, len(s["keys_sent"]), len(s["prompts"]), len(y["keys_sent"])))


if __name__ == "__main__":
    main()

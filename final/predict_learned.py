"""Predict (laptop only, nothing is run) what a folder of learned reply files would find, using the referees.

Same referee functions as final/v3_predict.py (explorer/predict_coverage.py, Python copies of each sample's reply
handling).  The difference: this reads the exact reply files that will be sent in the VM (explorer/<dir>/S*.json, after
de-duplication and the cap), so the prediction matches the VM run one to one.  Write the output into FINAL_PROGRESS.md
BEFORE the VM session.

    python final/predict_learned.py explorer/learned_v3_dev
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "explorer"))
import predict_coverage as pc            # noqa: E402  (read-only use of the referees)


def main():
    folder = sys.argv[1]
    with open(os.path.join(ROOT, "samples", "ground_truth.json"), encoding="utf-8") as f:
        gt = json.load(f)
    tot_found = tot_n = 0
    print(os.path.relpath(folder, ROOT))
    print("%-4s %-8s %-9s %s" % ("", "replies", "found", "what triggers"))
    for name in sorted(os.listdir(folder), key=lambda x: int(x[1:].split(".")[0]) if x.startswith("S") else 0):
        if not name.endswith(".json"):
            continue
        s = name[:-5]
        if s not in pc.REFEREE:
            continue
        with open(os.path.join(folder, name), encoding="utf-8") as f:
            replies = [r["text"] for r in json.load(f)["replies"]]
        found, n = pc.coverage(s, replies, gt)
        trig = sorted({h[0] + ":" + h[1] for h in (pc.REFEREE[s](r) for r in replies) if h})
        tot_found += found
        tot_n += n
        print("%-4s %-8d %-9s %s" % (s, len(replies), "%d/%d" % (found, n), "; ".join(trig) or "-"))
    print("ALL  %d/%d" % (tot_found, tot_n))


if __name__ == "__main__":
    main()

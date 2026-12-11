"""Stage 3 v3, step 2: PREDICT (on the laptop, no VM) what the local model's answers would trigger.

Uses the "referee" functions in explorer/predict_coverage.py (Python copies of each
sample's reply handling, written from the C sources earlier; they were checked against
the VM results before).  Nothing is executed.  The VM run later confirms or refutes this.

For one folder of answers (results/final/v3/<model>_t<temp>/) it prints, per sample:
  distinct   how many different answers the model gave (out of N)
  trigger    share of answers that trigger at least one ground-truth behaviour
  found      ground-truth behaviours found with all N answers
  newline    answers containing a line break (the frozen fake server sends one line per reply)
and the mean number of behaviours found (of 23) when each sample gets only k answers.

    python final/v3_predict.py results/final/v3/qwen2.5_3b-instruct_t0.7
"""
import json
import os
import random
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "explorer"))
import predict_coverage as pc            # noqa: E402  (read-only use of the referees)

SHUFFLES = 2000


def load(folder):
    out = {}
    for name in os.listdir(folder):
        if name.endswith(".jsonl"):
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                out[name[:-6]] = [json.loads(line) for line in f if line.strip()]
    return out


def main():
    folder = sys.argv[1]
    with open(os.path.join(ROOT, "samples", "ground_truth.json"), encoding="utf-8") as f:
        gt = json.load(f)
    data = load(folder)
    samples = sorted((s for s in data if s in pc.REFEREE), key=lambda x: int(x[1:]))
    total = sum(len(gt[s]["behaviours"]) for s in samples)

    print(os.path.relpath(folder, ROOT))
    print("%-4s %-8s %-8s %-8s %-8s %s" % ("", "distinct", "trigger", "found", "newline", "answers that trigger something"))
    per_sample = {}
    for s in samples:
        replies = [r["reply"] for r in data[s]]
        hits = [pc.REFEREE[s](r) for r in replies]
        trig = [h for h in hits if h]
        found, n = pc.coverage(s, replies, gt)
        per_sample[s] = (replies, gt)
        top = sorted({(h[0] + ":" + h[1]) for h in trig})
        print("%-4s %-8d %-8s %-8s %-8d %s" % (
            s, len(set(replies)), "%d/%d" % (len(trig), len(replies)), "%d/%d" % (found, n),
            sum("\n" in r for r in replies), "; ".join(top) or "-"))

    rng = random.Random(6747)
    print("\nMean behaviours found (of %d) when every sample gets k answers (random draws, %d shuffles):" % (total, SHUFFLES))
    row = []
    for k in (1, 2, 5, 10, 30):
        totals = []
        for _ in range(SHUFFLES):
            t = 0
            for s in samples:
                replies = per_sample[s][0][:]
                rng.shuffle(replies)
                t += pc.coverage(s, replies[:k], gt)[0]
            totals.append(t)
        row.append("k=%d: %.1f" % (k, statistics.fmean(totals)))
    print("  " + "   ".join(row))


if __name__ == "__main__":
    main()

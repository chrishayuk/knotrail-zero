"""Supplemental sensitivity test. No new experience, early exit at the time limit."""

import time
import sys
from offline import train
from common_acq import store

if __name__ == "__main__":
    deadline = float(sys.argv[1])
    for seed in range(1, 17):
        for k in range(3):
            if time.time() >= deadline:
                sys.exit()
            train(k, seed, 4, 768, ["promote", "flat", "uniform"])
        # Only a complete set counts. No best-seed selection.
        store(f"repeat-{seed}.json", dict(seed=seed, histories=3))

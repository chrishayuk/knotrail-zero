"""Bounded monitored single-lane research using the existing guard."""

from pathlib import Path
import sys
import signal
import time

sys.path.insert(0, "foundation/night")
import guard
from resume import retry

guard.cutoff = time.time() + 3600
guard.lab = Path("work/consequences")
signal.signal(signal.SIGTERM, guard.stop)
for task in sys.argv[1:]:
    assert task in ("backward", "examine", "direct_fit", "matches", "replicate")

    def run():
        if not guard.supervise("../consequences/" + task):
            raise SystemExit("STOP or deadline")

    retry(task, run, print)

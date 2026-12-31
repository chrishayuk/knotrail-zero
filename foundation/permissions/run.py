"""Bounded monitored single-lane research using the existing guard."""

from pathlib import Path
import sys
import signal
import time

sys.path.insert(0, "foundation/night")
import guard
from resume import retry

guard.cutoff = time.time() + 3600
guard.lab = Path("work/permissions")
signal.signal(signal.SIGTERM, guard.stop)
for task in sys.argv[1:]:
    assert task in (
        "generate",
        "select_fit",
        "assess",
        "replicate",
        "seeds",
        "verify",
        "feedback",
    )

    def run():
        if not guard.supervise("../permissions/" + task):
            raise SystemExit("STOP or deadline")

    retry(task, run, print)

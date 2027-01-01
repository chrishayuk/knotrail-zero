import sys
import signal
import time
from pathlib import Path

sys.path.insert(0, "foundation/night")
import guard
from resume import retry

guard.lab = Path("work/ancestry")
guard.cutoff = time.time() + 1800
signal.signal(signal.SIGTERM, guard.stop)
for task in sys.argv[1:]:
    assert task in ("origins", "acquisition", "prospect", "examine", "check_ancestry")

    def run():
        if not guard.supervise("../ancestry/" + task):
            raise SystemExit("pressure, stop or deadline")

    retry(task, run, print)

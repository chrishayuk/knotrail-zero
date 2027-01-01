import sys
import signal
import time
from pathlib import Path

sys.path.insert(0, "foundation/night")
import guard
from resume import retry

guard.lab = Path("work/judgement")
guard.cutoff = time.time() + 1800
signal.signal(signal.SIGTERM, guard.stop)
for task in sys.argv[1:]:
    assert task in (
        "fit",
        "panels",
        "evaluate",
        "verify",
        "new_fits",
        "replicate",
        "check_replica",
    )

    def run():
        if not guard.supervise("../judgement/" + task):
            raise SystemExit("pressure, stop or deadline")

    retry(task, run, print)

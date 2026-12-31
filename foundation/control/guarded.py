import sys
import signal
import time
from pathlib import Path

sys.path.insert(0, "foundation/night")
import guard
from resume import retry

guard.lab = Path("work/control")
guard.cutoff = time.time() + 1800
signal.signal(signal.SIGTERM, guard.stop)
for task in sys.argv[1:]:
    assert task in (
        "teach",
        "fit",
        "screen",
        "exam",
        "verify_control",
        "reuse",
        "verify_reuse",
        "paired",
        "native_exam",
        "audit_native",
    )

    def run():
        if not guard.supervise("../control/" + task):
            raise SystemExit("pressure, stop or deadline")

    retry(task, run, print)

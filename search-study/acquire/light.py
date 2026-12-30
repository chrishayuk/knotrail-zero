"""Run exactly one isolated low-priority worker group. On a busy 16-core host, throttle each group to 20% of one core."""

import datetime
import os
import shutil
import signal
import subprocess
import sys
from pathlib import Path

env = os.environ.copy()
for name in (
    "RAYON_NUM_THREADS",
    "CARGO_BUILD_JOBS",
    "OPENBLAS_NUM_THREADS",
    "OMP_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
    "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
):
    env[name] = "1"
env["CUDA_VISIBLE_DEVICES"] = ""


def start():
    os.nice(17)


def snapshot():
    pressure = int(
        subprocess.check_output(["sysctl", "-n", "kern.memorystatus_vm_pressure_level"])
    )
    space = shutil.disk_usage(".").free // 2**30
    procs = subprocess.check_output(["ps", "-Ao", "pgid=,pcpu=,rss=,comm="], text=True)
    outside = qlm = mem = 0
    for row in procs.splitlines():
        parts = row.split(None, 3)
        if len(parts) < 4:
            continue
        group, cpu, rss, path = parts
        if int(group) == child.pid:
            mem += int(rss)
        else:
            outside += float(cpu)
            if "qlm" in path.lower():
                qlm += float(cpu)
    return pressure, space, outside, qlm, mem // 1024


assert len(sys.argv) > 1
Path("work/iii").mkdir(parents=True, exist_ok=True)
child = subprocess.Popen(
    sys.argv[1:], env=env, start_new_session=True, preexec_fn=start
)
paused = False
try:
    with Path("work/iii/resources.txt").open("a") as f:
        t = 0
        while child.poll() is None:
            p, space, load, qlm, mem = snapshot()
            freeze = p != 1 or space < 30 or qlm > 400 or mem > 6144
            if load > 1250:
                freeze |= t % 5 != 0
            elif load > 1100:
                freeze |= t % 2 != 0
            if freeze != paused or t % 30 == 0:
                print(
                    datetime.datetime.now(datetime.timezone.utc).isoformat(
                        timespec="seconds"
                    ),
                    child.pid,
                    p,
                    space,
                    round(load),
                    round(qlm),
                    mem,
                    "pause" if freeze else "run",
                    file=f,
                    flush=True,
                )
            if freeze != paused and child.poll() is None:
                os.killpg(child.pid, signal.SIGSTOP if freeze else signal.SIGCONT)
                paused = freeze
            t += 1
            try:
                child.wait(timeout=2)
            except subprocess.TimeoutExpired:
                pass
finally:
    if child.poll() is None:
        os.killpg(child.pid, signal.SIGCONT)
        os.killpg(child.pid, signal.SIGTERM)
sys.exit(child.returncode)

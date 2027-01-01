"""Bounded single-lane supervision. Neither benchmark group is controlled here."""

import datetime as dt
import os
import sys
import shutil
import subprocess
import signal
import time
import fcntl
import re
import resource
from pathlib import Path

lab = Path("work/night")
cutoff = dt.datetime(2026, 12, 31, 8, 52, tzinfo=dt.timezone.utc).timestamp()
lock = (lab / "lock").open("a")
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
env = dict(os.environ, CUDA_VISIBLE_DEVICES="", PYTHONUNBUFFERED="1")
for (
    k
) in "OMP_NUM_THREADS MKL_NUM_THREADS NUMEXPR_NUM_THREADS CARGO_BUILD_JOBS VECLIB_MAXIMUM_THREADS OPENBLAS_NUM_THREADS RAYON_NUM_THREADS".split():
    env[k] = "1"


def snapshot(group):
    pressure = int(
        subprocess.check_output(["sysctl", "-n", "kern.memorystatus_vm_pressure_level"])
    )
    space = shutil.disk_usage(".").free // 2**30
    raw = subprocess.check_output(["ps", "-Ao", "pgid=,pcpu=,rss=,comm="], text=True)
    outside = projects = rss = 0
    for row in raw.splitlines():
        parts = row.split(None, 3)
        if len(parts) != 4:
            continue
        pg, cpu, kb, cmd = parts
        if int(pg) == group:
            rss += int(kb)
        else:
            outside += float(cpu)
            if any(
                tag in cmd.lower()
                for tag in ["qlm", "maths", "organise", "learn-bench"]
            ):
                projects += float(cpu)
    load = round(os.getloadavg()[0], 1)
    try:
        therm = subprocess.run(
            ["pmset", "-g", "therm"], capture_output=True, text=True, timeout=4
        )
        levels = re.findall(r"CPU_Speed_Limit\s*=\s*(\d+)", therm.stdout)
    except subprocess.TimeoutExpired:
        levels = []
    speed = int(levels[-1]) if levels else None
    pause = (
        pressure != 1
        or space < 40
        or load > 20
        or outside > 800
        or projects > 350
        or rss > 3 * 1024 * 1024
        or (speed is not None and speed < 95)
    )
    return pause, (
        pressure,
        space,
        round(outside),
        round(projects),
        rss // 1024,
        speed,
        load,
    )


def stamp():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def stop(*args):
    raise SystemExit(2)


def supervise(stage, args=()):
    if time.time() >= cutoff or (lab / "STOP").exists():
        return False
    child = subprocess.Popen(
        [
            "/usr/sbin/taskpolicy",
            "-b",
            "/usr/bin/nice",
            "-n",
            "19",
            sys.executable,
            f"foundation/night/{stage}.py",
            *args,
        ],
        env=env,
        start_new_session=True,
    )
    print(stamp(), stage, child.pid, flush=True)
    paused = False
    start = resource.getrusage(resource.RUSAGE_CHILDREN)
    try:
        i = 0
        with (lab / "resources.log").open("a") as log:
            while child.poll() is None:
                remaining = cutoff - time.time()
                if (lab / "STOP").exists() or remaining <= 0:
                    return False
                pause, state = snapshot(child.pid)
                if i % 6 == 0 or pause != paused:
                    print(
                        stamp(),
                        child.pid,
                        *state,
                        "pause" if pause else "run",
                        file=log,
                        flush=True,
                    )
                if pause != paused and child.poll() is None:
                    os.killpg(child.pid, signal.SIGSTOP if pause else signal.SIGCONT)
                    paused = pause
                i += 1
                try:
                    child.wait(timeout=min(10, remaining))
                except subprocess.TimeoutExpired:
                    pass
        if child.returncode:
            raise subprocess.CalledProcessError(child.returncode, child.args)
        u = resource.getrusage(resource.RUSAGE_CHILDREN)
        print(
            stamp(),
            stage,
            "done, child group plus monitoring CPU s",
            round(u.ru_utime + u.ru_stime - start.ru_utime - start.ru_stime, 2),
            flush=True,
        )
        return True
    finally:
        if child.poll() is None:
            os.killpg(child.pid, signal.SIGCONT)
            os.killpg(child.pid, signal.SIGTERM)
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                child.wait()


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, stop)
    for stage in sys.argv[1:]:
        if stage not in (
            "evidence",
            "learners",
            "qualification",
            "priorities",
            "verify",
        ):
            raise ValueError(stage)
        if not supervise(stage):
            break
    print(stamp(), "Research slot closed", flush=True)

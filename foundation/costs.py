"""Paired process CPU and logical file lengths for the real VI priority continuation."""

from pathlib import Path
import gzip
import json
import statistics
import sys
import tempfile
import resource
import subprocess


def cpu():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime + r.ru_stime


def run(exe, modern):
    with tempfile.TemporaryDirectory(dir="work") as scratch:
        folder = Path(scratch)
        state = folder / "state"
        src = folder / "legacy" if modern else state
        src.write_bytes(
            gzip.decompress(
                Path("search-study/vi/results/single/entry.gz").read_bytes()
            )
        )
        if modern:
            subprocess.check_output(
                ["work/convert/release/knotrail-convert", "--repository", src, state]
            )

        def size():
            return sum(p.stat().st_size for p in folder.glob("state*"))

        initial = size()
        before = cpu()
        response = subprocess.check_output([exe, "vi-step", state, "2"])
        return cpu() - before, initial, size(), response


if __name__ == "__main__":
    timings = [[], []]
    sizes = [None, None]
    traces = set()
    for i in range(5):
        for j in [i % 2, 1 - i % 2]:
            elapsed, start, end, trace = run([sys.argv[1], "work/vi/learn"][j], bool(j))
            timings[j].append(elapsed)
            sizes[j] = [start, end]
            traces.add(trace)
    assert len(traces) == 1
    print(
        json.dumps(
            dict(
                VI_bytes_before_after_by_core=sizes,
                VI_cpu_seconds=[statistics.median(t) for t in timings],
                samples=timings,
            ),
            indent=2,
        )
    )

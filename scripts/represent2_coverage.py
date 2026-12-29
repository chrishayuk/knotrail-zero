"""Second autonomous diagnostic. The training path imports no solver or network."""

import csv
import json
from pathlib import Path
from random import Random
import resource
import subprocess
import sys
import time

from represent2_self import (
    engine,
    key,
    lab as original,
    ledger,
    mirror,
    out,
    record,
    seeds,
)

base = original.parent / "coverage"
base.mkdir(exist_ok=True)
random_teacher = "target/release/examples/relations_distribution"
fit_seeds = (307101, 307102)


def timed(tag, args, data):
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    start = time.monotonic()
    result = subprocess.run(args, capture_output=True, text=True, input=data)
    elapsed = time.monotonic() - start
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    if result.returncode:
        raise RuntimeError(result.stderr)
    (base / (tag + ".time")).write_text(
        f"{tag},{elapsed:.3f},{after.ru_utime - before.ru_utime:.3f},{after.ru_stime - before.ru_stime:.3f},{after.ru_maxrss}\n"
    )
    record(base / (tag + ".log"), " ".join(args) + "\n" + result.stderr)
    print(tag, round(elapsed, 3), flush=True)
    return result.stdout


def generate():
    for seed in seeds:
        name = f"random-{seed}"
        file = base / (name + ".visits")
        if not file.exists():
            record(
                file,
                timed(
                    name,
                    [random_teacher, str(seed)],
                    (original / f"{seed}.starts").read_text(),
                ),
            )


def trajectories(kind):
    banned = set((original / "exclude.txt").read_text().splitlines())
    result = []
    for seed in seeds:
        src = (
            base / f"random-{seed}.visits"
            if kind == "random"
            else original / f"{seed}.visits"
        )
        starts = (original / f"{seed}.starts").read_text().splitlines()
        sequences = starts.copy()
        guided = {
            int(i): v
            for i, s, c, *v in map(
                str.split, (original / f"{seed}.visits").read_text().splitlines()
            )
            if len(s) == 6
        }
        visits = 0
        for r in src.read_text().splitlines():
            i, s, c, *v = r.split()
            j = int(i)
            assert sequences[j] == s and s.count(c) < 6
            sequences[j] += c
            if len(s) == 6:
                assert v == guided[j]
            counts = list(map(int, v))
            assert len(counts) == 7 and sum(counts) == 511
            visits += 1
            if key(s) in banned:
                continue
            threshold = 4 * max(counts)
            mask = "".join(
                "X" if s.count(str(a)) == 6 else str(int(n * 5 >= threshold))
                for a, n in enumerate(counts)
            )
            if "0" in mask:
                result.append((f"{kind}/{seed}/{j}", s, mask))
        assert all(len(s) > 6 for s in sequences)
        print(kind, seed, visits, flush=True)
    return result


def prepare():
    pools = []
    for i, k in enumerate(("guided", "random")):
        rows = trajectories(k)
        Random(307091 + i).shuffle(rows)
        print(k, len(rows), flush=True)
        assert len(rows) >= 16384
        pools.append(rows)
    g, r = pools
    for kind, rows in [
        ("guided", g[:16384]),
        ("random", r[:16384]),
        ("mixed", g[:8192] + r[:8192]),
        ("full", g + r),
    ]:
        last = {}
        text = []
        for source, s, m in rows:
            if len(last.get(source, "")) < len(s):
                last[source] = s
            text.extend([f"0 {s} {m}\n", f"0 {s.translate(mirror)} {m[::-1]}\n"])
        path = base / f"{kind}.txt"
        record(path, "".join(text))
        record(base / f"{kind}.sources", "".join(f"{k} {s}\n" for k, s, _ in rows))
        path = out / f"mine-coverage-{kind}.csv"
        if not path.exists():
            record(
                path,
                timed(
                    "mine-" + kind,
                    [engine, "mine", "real"],
                    "\n".join(last.values()) + "\n",
                ),
            )
        assert path.is_file()
        masks = sorted(
            int(a["shape"], 16)
            for a in csv.DictReader(path.open())
            if int(a["minimum"]) >= max(32, len(last) / 10)
        )
        assert masks
        code = "/".join(f"{x:x}" for x in masks)
        record(base / f"{kind}.shapes", code)
        print(kind, len(last), code, flush=True)


def fit():
    specs = {}
    for kind in ("guided", "random", "mixed", "full"):
        cases = str(base / f"{kind}.txt")
        shapes = (base / f"{kind}.shapes").read_text()
        for rate in [0, 5] if kind == "full" else [0]:
            tag = f"{kind}-{rate}"
            head = base / tag
            log = out / ("coverage-rules-" + tag + ".txt")
            if not log.exists():
                record(
                    log,
                    timed(
                        "rule-" + tag,
                        [
                            engine,
                            "gate",
                            cases,
                            "spread",
                            shapes,
                            "80",
                            str(rate / 100),
                            str(head),
                        ],
                        "",
                    ),
                )
        for seed in fit_seeds if kind != "full" else fit_seeds[:1]:
            for inputs in ("raw", "spread"):
                name = f"{kind}-{inputs}-{seed}"
                file = base / (name + ".diag")
                cmd = [
                    engine,
                    "fit",
                    cases,
                    inputs,
                    shapes if inputs == "spread" else "-",
                    str(seed),
                    "512",
                    "6",
                    "8",
                    "1e-05",
                    "learn",
                    str(file),
                ]
                if not file.exists():
                    record(base / (name + ".loss"), timed(name, cmd, ""))
                assert (base / (name + ".log")).read_text().splitlines()[0] == " ".join(
                    cmd
                )
                specs[name] = [str(file) + ".initial", "share"]
                if inputs == "spread":
                    if kind == "full":
                        specs["relaxed"] = [*specs[name], str(base / "full-5.rules")]
                    specs[name].append(str(base / f"{kind}-0.rules"))
    record(out / "coverage.json", json.dumps(specs, indent=2) + "\n")
    ledger(
        "coverage",
        sorted(p for p in base.iterdir() if p.suffix not in (".time",))
        + [
            out / "coverage.json",
            out / "coverage.md",
            out / "coverage-starts.txt",
            out / "players.sha256",
            Path("examples/relations_distribution.rs"),
            Path(__file__).resolve().relative_to(Path.cwd()),
        ],
    )


if __name__ == "__main__":
    for name in sys.argv[1:]:
        {"generate": generate, "prepare": prepare, "fit": fit}[name]()

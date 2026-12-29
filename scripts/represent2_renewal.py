"""Fit new programs on filtered game observations. Exclusions use identities only."""

import csv
from itertools import islice
import json
from hashlib import sha256
from io import StringIO
from pathlib import Path
from random import Random
import runpy
import subprocess
import sys

from represent2_self import lab as original, key, engine, record, ledger, out, mirror
from represent2_coverage import base, timed
from represent2_horizon import teacher

folder = original.parent / "renewal"
folder.mkdir(exist_ok=True)
starts = out / "renewal-starts.txt"
streams = range(307120, 307126)
counts = (8, 32, 128, 512, 1024)


def excluded():
    return runpy.run_path("scripts/crossover-reserve.py")


def plan():
    old = excluded()
    identity = old["key"]
    used = old["used"].copy()
    for p in [out / "coverage-starts.txt", out / "openings.txt"]:
        for s in p.read_text().splitlines():
            used.update([identity(s), identity(s[:6])])
    boards = {
        key(r.split()[2])
        for r in (original.parent / "fresh.txt").read_text().splitlines()
    }
    boards.update(key(r["moves"]) for r in old["rows"])
    for p in [
        *Path("work/zero-iii").glob("path-30100?.txt"),
        *base.glob("*.visits"),
        *original.glob("*.visits"),
    ]:
        boards.update(
            key(s)
            for r in p.read_text().splitlines()
            if len(s := r.split()[1]) in (8, 10)
        )
    rng = Random(307110)
    selected = []
    for size in (8, 10):
        group = []
        for _ in range(500000):
            s = "".join(str(rng.randrange(7)) for _ in range(size))
            if (
                identity(s[:6]) in used
                or identity(s[:8]) in used
                or key(s) in boards
                or not old["valid"](s)
            ):
                continue
            used.update([identity(s[:6]), identity(s[:8]), identity(s)])
            group.append(s)
            if len(group) == 256:
                break
        assert len(group) == 256
        selected.extend(group)
    record(starts, "\n".join(selected) + "\n")
    print("drawn", len(selected), flush=True)


def infer(tag, games):
    latest = list(games)
    target = out / f"mine-renewal-{tag}.csv"
    if not target.exists():
        result = subprocess.check_output(
            [engine, "mine", "real"], input="\n".join(latest) + "\n", text=True
        )
        record(target, result)
    shapes = sorted(
        int(r["shape"], 16)
        for r in csv.DictReader(target.open())
        if int(r["minimum"]) >= max(32, len(latest) / 10)
    )
    return "/".join(f"{m:x}" for m in shapes) or "-"


def trajectories(seed):
    # Environment supplies a random legal trajectory up to the final move.
    from represent2_replication import draws

    old = excluded()
    blocked = old["used"].copy()
    f = old["key"]
    for path in (starts, out / "openings.txt", out / "coverage-starts.txt"):
        blocked.update(f(s[:6]) for s in path.read_text().splitlines())
    banned = set((original / "exclude.txt").read_text().splitlines())
    lines = list(islice(draws(seed, 4096, blocked), 1024))
    assert len(lines) == 1024
    record(folder / f"{seed}.games", "\n".join(lines) + "\n")
    states = [
        (j, s[:t])
        for j, s in enumerate(lines)
        for t in range(6, len(s) + 1)
        if key(s[:t]) not in banned
    ]
    data = folder / f"{seed}.evidence"
    if not data.exists():
        val = subprocess.check_output(
            [teacher], input="".join(s + "\n" for j, s in states), text=True
        )
        record(data, "\n".join(val.splitlines()[1::4]) + "\n")
    examples = []
    for (j, pos), line in zip(states, data.read_text().splitlines(), strict=True):
        d, s, mask, n = line.split()
        assert d == "2" and pos == s
        examples.append((j, s, mask))
    return examples


def stream():
    table = StringIO()
    writer = csv.writer(table, lineterminator="\n")
    writer.writerow(
        "seed games observed states decisions shapes predicates bytes hash".split()
    )
    for seed in streams:
        data = trajectories(seed)
        for n in counts:
            tag = f"{seed}-{n}"
            latest = {j: s for j, s, m in data if j < n}
            masks = infer(tag, latest.values())
            text = "".join(
                f"{j} {s} {m}\n{j} {s.translate(mirror)} {m[::-1]}\n"
                for j, s, m in data
                if j < n and "0" in m
            )
            path = folder / f"{tag}.txt"
            record(path, text)
            if masks != "-":
                args = [
                    engine,
                    "gate",
                    str(path),
                    "spread",
                    masks,
                    "80",
                    "0",
                    str(folder / tag),
                ]
                # Preserve the fitting sample when writing the residual stream.
                args[-1] += "-fit"
                output = subprocess.check_output(args, text=True)
            else:
                output = ""
                record(folder / f"{tag}-fit.rules", "")
            record(folder / f"{tag}.description", output)
            rules = (folder / f"{tag}-fit.rules").read_bytes()
            writer.writerow(
                [
                    seed,
                    n,
                    len(latest),
                    sum(j < n for j, s, m in data),
                    len(text.splitlines()) // 2,
                    masks,
                    len(output.splitlines()),
                    len(rules),
                    sha256(rules).hexdigest(),
                ]
            )
            print(tag, masks, len(output.splitlines()), flush=True)
    record(out / "renewal.csv", table.getvalue())


def models():
    latest = {}
    for source, s in map(str.split, (base / "full.sources").read_text().splitlines()):
        if len(s) > len(latest.get(source, "")):
            latest[source] = s
    shapes = infer("pooled", latest.values())
    for k in ("spread", "mixed"):
        name = "compact-" + k
        dest = folder / (name + ".diag")
        args = [
            engine,
            "fit",
            str(base / "full.txt"),
            k,
            shapes,
            "307115",
            "256",
            "4",
            "16",
            "1e-05",
            "learn",
            str(dest),
        ]
        if not dest.exists():
            record(folder / (name + ".loss"), timed(name, args, ""))
        assert (base / (name + ".log")).read_text().splitlines()[0] == " ".join(args)
    spec = {}
    first = next(
        r
        for r in csv.DictReader((out / "renewal.csv").open())
        if r["seed"] == str(streams[0]) and r["games"] == "1024"
    )
    geometry = first["shapes"]
    program = str(folder / f"{streams[0]}-1024-fit.rules")
    for k, source in [
        ("direct", "direct"),
        ("pooled", str(base / "full-spread-307101.diag.initial")),
        *[(k, str(folder / f"compact-{k}.diag.initial")) for k in ("spread", "mixed")],
    ]:
        for mode in ("plain", "filter"):
            spec[k + "-" + mode] = [
                source,
                geometry if geometry != "-" else shapes,
                program,
                mode,
            ]
    record(out / "renewal.json", json.dumps(spec, indent=2) + "\n")
    ledger(
        "renewal",
        sorted(folder.iterdir())
        + sorted(out.glob("mine-renewal-*.csv"))
        + [
            out / f
            for f in (
                "renewal.json",
                "renewal.csv",
                "renewal.md",
                "renewal-starts.txt",
                "filter.sha256",
                "coverage.sha256",
            )
        ]
        + [Path("scripts/represent2_renewal.py")],
    )


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        {"plan": plan, "stream": stream, "models": models}[arg]()

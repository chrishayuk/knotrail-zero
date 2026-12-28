"""Bind both new fits, the frozen comparison and the exclusion ledgers."""
from hashlib import sha256
from pathlib import Path
from secrets import randbits
from sys import argv

from frozen import check

out, work = map(Path, argv[1:])
studies = ["achievable", "realise", "handoff"]
refs = [Path("results") / study / "freeze.sha256" for study in studies]
for path in refs:
    check(path)
with (out / "exclusions.sha256").open("x") as f:
    for p in sorted([work / "mask", *work.glob("*/sixth-*"), *work.glob("*/lessons-*")]):
        f.write(f"{sha256(p.read_bytes()).hexdigest()}  {p}\n")
assert len((out / "exclusions.sha256").read_text().splitlines()) == 25
paths = [*Path("src").rglob("*.rs"), Path("Cargo.toml"), Path("Cargo.lock"), *refs,
         Path("results/handoff/streams.txt"), Path("results/handoff/draws.txt"),
         out / "protocol.md", out / "exclusions.sha256", Path(__file__).relative_to(Path.cwd())]
with (out / "calibration.sha256").open("x") as f:
    for s in [101, 102, 103, 1, 2, 3]:
        p = Path("work/specialise") / f"teacher-{s}-500" / "boards"
        f.write(f"{sha256(p.read_bytes()).hexdigest()}  {p}\n")
paths.append(out / "calibration.sha256")
for name in ["a", "b"]:
    for seed in [101, 102, 103, 1, 2, 3]:
        assert (out / name / f"selected-{seed}.txt").read_text().splitlines()[1].startswith("history ")
    paths.extend((out / name).rglob("*.txt"))
with (out / "freeze.sha256").open("x") as f:
    for path in sorted(paths):
        f.write(f"{sha256(path.read_bytes()).hexdigest()}  {path}\n")
spent = set()
for study in studies:
    spent.update((Path("results") / study / "streams.txt").read_text().split())
with (out / "streams.txt").open("x") as f:
    for _ in range(8):
        key = str(randbits(60))
        assert key not in spent
        spent.add(key)
        f.write(key + "\n")

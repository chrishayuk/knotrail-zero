"""Verify training provenance and the spent draws before making new keys."""
from hashlib import file_digest
from pathlib import Path
from secrets import randbits
from sys import argv

from frozen import check

out, work = map(Path, argv[1:])
base = Path("results/handoff-replica")
studies = ["achievable", "realise", "handoff", "handoff-replica"]
refs = [Path("results") / name / "freeze.sha256" for name in studies]
for path in refs:
    check(path)
for name in ["exclusions", "calibration"]:
    check(base / f"{name}.sha256")
assert (out / "replay-draws.txt").read_bytes() == (base / "draws.txt").read_bytes()
assert (work / "mask").stat().st_size == 7_089_170 * 16


def write_manifest(dest, paths):
    with dest.open("x") as output:
        for p in sorted(set(paths)):
            with p.open("rb") as f:
                output.write(f"{file_digest(f, 'sha256').hexdigest()}  {p}\n")


paths = [Path("Cargo.toml"), Path("Cargo.lock"), Path("scripts/accumulate-freeze.py"),
         out / "protocol.md", out / "replay-draws.txt", base / "draws.txt", base / "streams.txt",
         out / "inputs.sha256", *refs, *Path("src").rglob("*.rs")]
inputs = [work / "mask"]
for s in [101, 102, 103, 1, 2, 3]:
    for arm in ["free", "strict"]:
        for step in [10, 100, 500]:
            assert (out / f"plan-{s}-{arm}-{step}.txt").is_file()
    assert len((out / f"train-{s}.txt").read_text().splitlines()) == 1001
    paths.extend([out / f"size-{s}.txt", out / f"train-{s}.txt"])
    folder = "repair" if s > 3 else "capability"
    path = Path("work") / folder / f"R-{s}-500"
    for kind in ["slow", "fast", "merge", "pre", "wake"]:
        inputs.extend(path.glob(f"*-{kind}.model"))
    paths.extend(Path("results/specialise/players").glob(f"teacher-{s}-*.zero"))
paths.extend(out.glob("plan-*.txt"))
for study in ["select", "generalise", "continue", "adversary"]:
    paths.extend((Path("results") / study / "rules").glob("*.*"))
write_manifest(out / "inputs.sha256", inputs)
write_manifest(out / "freeze.sha256", paths)
spent = set()
for study in studies:
    spent.update((Path("results") / study / "streams.txt").read_text().split())
with (out / "streams.txt").open("x") as f:
    for _ in range(4):
        key = str(randbits(60))
        assert key not in spent
        spent.add(key)
        f.write(key + "\n")

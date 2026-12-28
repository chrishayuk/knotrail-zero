"""Verify the prior studies and freeze all SYMMETRY players before new draws."""
from hashlib import file_digest
from pathlib import Path
from secrets import randbits
from sys import argv
from frozen import check

if not __debug__:
    raise RuntimeError("Enable assertions")
out, work = map(Path, argv[1:])
if (out / "freeze.sha256").exists() or (out / "streams.txt").exists():
    raise FileExistsError("Use a new study directory")
prior = [Path("results") / p for p in
         ("achievable", "realise", "handoff", "handoff-replica", "accumulate", "behaviour", "interfere", "trust")]
paths = [p / "freeze.sha256" for p in prior]
paths += [prior[4] / "players.sha256", prior[4] / "inputs.sha256", prior[3] / "calibration.sha256"]
for p in paths:
    check(p)


def digest(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


for line in (prior[-1] / "scratch.sha256").read_text().splitlines():
    expected, name = line.split()
    assert digest(Path("work/trust") / name) == expected
assert (work / "mask").stat().st_size == 7_115_154 * 16
assert len((work / "spent").read_text().splitlines()) == 2400
with (out / "scratch.sha256").open("x") as f:
    for name in ["mask", "spent"]:
        print(digest(work / name), name, sep="  ", file=f)
paths.extend([Path(__file__).relative_to(Path.cwd()), Path("Cargo.lock"), Path("Cargo.toml"),
              *Path("src").rglob("*.rs"), *[p / "streams.txt" for p in prior],
              out / "protocol.md", out / "scratch.sha256", out / "map.txt",
              out / "discovery.txt", out / "exposure.txt"])
for s in (101, 102, 103, 1, 2, 3):
    for prefix in ("specialists", "breaks", "route", "fit"):
        paths.append(out / f"{prefix}-{s}.txt")
    for arm in ("repeat", "augment"):
        paths.append(out / "rules" / f"{s}-{arm}.txt")
    ab = (prior[-1] / f"mirror-{s}.txt").read_text().splitlines()[1].split()
    assert (out / f"route-{s}.txt").read_text().splitlines()[1].split()[-3:] == ab[1:4]
with (out / "freeze.sha256").open("x") as f:
    for p in sorted(set(paths)):
        print(digest(p), p, sep="  ", file=f)
spent = {k for p in prior for k in (p / "streams.txt").read_text().split()}
with (out / "streams.txt").open("x") as f:
    for _ in range(4):
        key = str(randbits(60))
        assert key not in spent
        print(key, file=f)
        spent.add(key)

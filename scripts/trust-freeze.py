"""Hash the candidates and their qualification record before drawing exam keys."""
from hashlib import file_digest
from pathlib import Path
from secrets import randbits
from sys import argv
from frozen import check

if not __debug__:
    raise RuntimeError("Enable assertions")
out, work = map(Path, argv[1:])
seeds = [101, 102, 103, 1, 2, 3]
past = [Path("results") / p for p in
        ("achievable", "realise", "handoff", "handoff-replica", "accumulate", "behaviour", "interfere")]
paths = [p / "freeze.sha256" for p in past]
paths += [past[4] / "players.sha256", past[4] / "inputs.sha256", past[3] / "calibration.sha256"]
for p in paths:
    check(p)


def digest(p):
    with p.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


assert digest(Path("work/interfere/mask")) == (past[-1] / "mask.sha256").read_text().split()[0]
assert (work / "mask").stat().st_size == 7_112_754 * 16
with (out / "scratch.sha256").open("w") as f:
    for name in ["mask", "wave-0", "wave-1"]:
        if name != "mask":
            assert len((work / name).read_text().splitlines()) == 8192
        print(digest(work / name), name, sep="  ", file=f)

paths.extend([Path(__file__).relative_to(Path.cwd()), Path("Cargo.lock"), Path("Cargo.toml"),
              *Path("src").rglob("*.rs"), *[p / "streams.txt" for p in past],
              out / "protocol.md", out / "populations.txt", out / "scratch.sha256"])
for s in seeds:
    for kind in ["support", "scores"]:
        paths.append(out / f"{kind}-{s}.txt")
    assert len(paths[-1].read_text().splitlines()) == 46
    for name in "full n1 n2 n5 n10 n25 n50 draft adaptive".split():
        paths.append(out / "rules" / f"{s}-{name}.txt")
        if name == "full":
            assert paths[-1].read_bytes() == (past[-1] / "rules" / f"{s}-lock10.txt").read_bytes()
with (out / "freeze.sha256").open("x") as f:
    for p in sorted(set(paths)):
        print(digest(p), p, sep="  ", file=f)
spent = {v for p in past for v in (p / "streams.txt").read_text().split()}
with (out / "streams.txt").open("x") as f:
    while len(keys := {str(randbits(60)) for _ in range(4)} - spent) != 4:
        pass
    for k in sorted(keys):
        print(k, file=f)

"""Record the fit and its ancestors before generating qualification keys."""
from hashlib import file_digest
from pathlib import Path
from secrets import randbits
from sys import argv
from frozen import check

out = Path(argv[1])
studies = ["achievable", "realise", "handoff", "handoff-replica", "accumulate"]
past = [Path("results") / name for name in studies]
manifests = [p / "freeze.sha256" for p in past]
base = past[-1]
manifests.extend([base / "players.sha256", base / "inputs.sha256",
                  past[-2] / "calibration.sha256", past[-2] / "exclusions.sha256"])
for manifest in manifests:
    check(manifest)
paths = [*manifests, *Path("src").rglob("*.rs"), *base.glob("*.txt"),
         *[p / "streams.txt" for p in past], Path("Cargo.toml"), Path("Cargo.lock"),
         Path(__file__).relative_to(Path.cwd()), out / "protocol.md"]
for s in [101, 102, 103, 1, 2, 3]:
    for name in ["sources", "patches", "tables", "trials"]:
        p = out / f"{name}-{s}.txt"
        paths.append(p)
        assert p.stat().st_size > 0
    assert len((out / f"sources-{s}.txt").read_text().splitlines()) == 907
    models = [line.split()[0] for line in (out / f"tables-{s}.txt").read_text().splitlines()[1:]
              if line.split()[1] == "0"]
    assert len(models) == len(set(models)) == 24
with (out / "freeze.sha256").open("x") as ledger:
    for p in sorted(set(paths)):
        with p.open("rb") as f:
            ledger.write(f"{file_digest(f,'sha256').hexdigest()}  {p}\n")
spent = {key for p in past for key in (p / "streams.txt").read_text().split()}
with (out / "streams.txt").open("x") as streams:
    for _ in range(4):
        key = str(randbits(60))
        assert key not in spent
        spent.add(key)
        streams.write(key + "\n")

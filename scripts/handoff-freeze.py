"""Freeze the threshold-only experiment before generating the four streams."""
from pathlib import Path
from secrets import randbits
from hashlib import sha256
from sys import argv
from frozen import check

out, work = map(Path,argv[1:])
refs = [Path(f"results/{study}/freeze.sha256") for study in ("achievable","realise")]
for path in refs:
    check(path)
mask=work/"mask"
with (out/"exclusions.sha256").open("x") as f:
    f.write(f"{sha256(mask.read_bytes()).hexdigest()}  {mask}\n")
paths=[*Path("src").rglob("*.rs"),Path("Cargo.lock"),Path("Cargo.toml"),*refs,
       Path("results/realise/draws.txt"),Path("results/realise/streams.txt"),
       out/"exclusions.sha256",out/"protocol.md"]
for s in [101,102,103,1,2,3]:
    paths.extend(out/f"{name}-{s}.txt" for name in ["trials","selected"])
with (out/"freeze.sha256").open("x") as f:
    for p in sorted(paths):
        f.write(f"{sha256(p.read_bytes()).hexdigest()}  {p}\n")
with (out/"streams.txt").open("x") as f:
    f.writelines(f"{randbits(60)}\n" for _ in range(4))

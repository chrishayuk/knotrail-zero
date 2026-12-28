"""Only used after the sixth-column continuation gates have been fitted."""
from hashlib import sha256
from pathlib import Path
from secrets import randbits
from sys import argv
from frozen import check

out, local = map(Path, argv[1:])
base = Path("results/achievable")
check(base/"freeze.sha256")
sources = [Path("Cargo.toml"), Path("Cargo.lock"), *Path("src").rglob("*.rs")]
refs = [base/name for name in ("freeze.sha256", "streams.txt", "draws.txt", "exclusions.sha256")]
files = [out/"protocol.md", *refs, *sources]
inputs = [local/"mask"]
for s in [101,102,103,1,2,3]:
    files.extend(out/f"{kind}-{s}.txt" for kind in ["learn","threshold"])
    files.extend(out/f"rules/{s}-1000-{name}.txt" for name in ["ordinary","complement","random"])
    inputs.append(local/f"lessons-{s}")
    assert len(inputs[-1].read_text().splitlines()) == 80000
for path, group in [("exclusions.sha256",inputs),("freeze.sha256",files+[out/"exclusions.sha256"])]:
    with (out/path).open("x") as f:
        for p in sorted(group):
            f.write(f"{sha256(p.read_bytes()).hexdigest()}  {p}\n")
with (out/"streams.txt").open("x") as f:
    f.writelines(f"{randbits(60)}\n" for _ in range(4))

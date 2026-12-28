"""Freeze a completed fit before generating eight one-use streams."""
from pathlib import Path
from hashlib import sha256
from secrets import randbits
import sys

out=Path(sys.argv[1])
scratch=Path(sys.argv[2])
seeds=(101,102,103,1,2,3)
files=[Path("Cargo.lock"),Path("Cargo.toml"),out/"protocol.md", *Path("src").rglob("*.rs")]
for s in seeds:
    files.extend(Path(f"results/specialise/players/teacher-{s}-{g}.zero") for g in [100,500])
    files.extend(Path(f"results/adversary/rules/{s}-1000-{m}.txt") for m in ["gate","uniform"])
    files.extend(out/f"{id_}-{s}.txt" for id_ in ("gate","learn","allocation","threshold"))
    for g in [250,500,750,1000]:
        for name in ("game","portfolio","execution","simple","gap"):
            files.append(out/f"rules/{s}-{g}-{name}.txt")
            if name!="gap":
                files.append(out/f"rules/{s}-{g}-{name}-route.txt")
    for method in ("ordinary","complement","random"):
        files.append(out/f"sixth/{s}-{method}.txt")
    files.append(out/f"sixth/lesson-{s}.txt")
local=[scratch/"mask",*(scratch/f"{name}-{s}" for s in seeds for name in ("allocation","fit","sixth"))]
def lines(paths):
    return ''.join(f"{sha256(p.read_bytes()).hexdigest()}  {p}\n" for p in sorted(paths))
with (out/"exclusions.sha256").open("x") as f:
    f.write(lines(local))
with (out/"freeze.sha256").open("x") as f:
    f.write(lines([*files,out/"exclusions.sha256"]))
with (out/"streams.txt").open("x") as f:
    f.writelines(f"{randbits(60)}\n" for _ in range(8))

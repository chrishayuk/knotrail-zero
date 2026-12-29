"""Deep ARENA comparison, using a non-timed copy with root-count output."""

from pathlib import Path
import subprocess
import sys
from hashlib import sha256
import torch
from compare import write, table, folder

sys.path.insert(0, "neural")
from external import ArenaNet
from player import position, search

torch.set_num_threads(1)
torch.set_num_interop_threads(1)
model = ArenaNet()
lab = Path("work/iv")
source = Path("search-study/iii/opponent/arena.cpp").read_text()
marker = "        int n=0,best=-1;"
assert source.count(marker) == 1
source = source.replace(marker, marker + " array<int,7> visits_out{};")
marker = "double q=j?"
assert source.count(marker) == 1
source = source.replace(marker, "visits_out[i]=count; " + marker)
marker = 'cout<<best<<" "<<n<<" "<<cpu()-start<<endl;'
assert source.count(marker) == 1
source = source.replace(
    marker, 'cout<<best; for(int v:visits_out)cout<<" "<<v; cout<<endl;'
)
(lab / "check.cpp").write_text(source)
exe = lab / "check"
subprocess.run(
    [
        "clang++",
        "-std=c++17",
        "-O3",
        "-framework",
        "Accelerate",
        str(lab / "check.cpp"),
        "-o",
        str(exe),
    ],
    check=True,
)
starts = Path("results/championship2/openings.txt").read_text().splitlines()
assert len(starts) == 512
rows = []
for sims, k in [(1000, 32), (10000, 4)]:
    lines = starts[:k]
    native = subprocess.check_output(
        [exe], input="".join(f"{sims} 0 {s}\n" for s in lines), text=True
    ).splitlines()
    for s, line in zip(lines, native, strict=True):
        n, *nv = map(int, line.split())
        root = search(model, [position(s)], sims)[0]
        pv = root.visits()
        assert sum(pv) == sum(nv) == sims - 1 and len(pv) == len(nv) == 7
        moved = sum(abs(i - j) for i, j in zip(pv, nv, strict=True)) // 2
        rows.append(
            [sims, s, root.choice(), n, moved, round(moved / (sims - 1), 7), *pv, *nv]
        )
    print(
        sims,
        "same choice",
        sum(a == b for _, _, a, b, *_ in rows[-k:]),
        "same tree counts",
        sum(row[4] == 0 for row in rows[-k:]),
        flush=True,
    )
table(
    "native.csv",
    "iterations position python native moved tv p0 p1 p2 p3 p4 p5 p6 n0 n1 n2 n3 n4 n5 n6",
    rows,
)
write(
    folder / "runtime.txt",
    "".join(
        f"{sha256(Path(p).read_bytes()).hexdigest()}  {p}\n"
        for p in [
            "work/iii/external.bin",
            "search-study/iii/opponent/arena.cpp",
            "neural/player.py",
            "neural/external.py",
        ]
    ).encode(),
)

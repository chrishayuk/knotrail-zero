"""Offline after freeze. Obtain diagnostic outcomes on conflicts and fresh families."""

from pathlib import Path
from hashlib import sha256
from concurrent.futures import ThreadPoolExecutor
import subprocess

root = Path("results/structure")
lab = Path("work/crossover")
assert (
    sha256((lab / "7x6.book").read_bytes()).hexdigest()
    == "f346cd449626fb81da93be0958e017ee854e5f74d85b6d38062357f5403aec53"
)
for row in (root / "students.sha256").read_text().splitlines():
    h, p = row.split()
    assert sha256(Path(p).read_bytes()).hexdigest() == h


def chunk(lines):
    seq = ["".join(str(int(c) + 1) for c in s) for s in lines]
    proc = subprocess.run(
        ["./pons", "-w", "-a"],
        cwd=lab,
        input="\n".join(seq) + "\n",
        capture_output=True,
        text=True,
        check=True,
    )
    output = []
    for k, row in zip(seq, proc.stdout.splitlines(), strict=True):
        actual, *scores = row.split()
        assert actual == k and len(scores) == 7
        output.append(
            "".join(
                "X" if v == -1000 else "LDW"[1 + (v > 0) - (v < 0)]
                for v in map(int, scores)
            )
        )
    return output


def solve(name, items):
    lines = list(dict.fromkeys(items))
    with ThreadPoolExecutor(4) as executor:
        groups = list(
            executor.map(chunk, [lines[i : i + 512] for i in range(0, len(lines), 512)])
        )
    txt = "".join(
        s + " " + v + "\n"
        for s, v in zip(lines, [r for group in groups for r in group], strict=True)
    )
    dest = root / f"{name}-labels.txt"
    if dest.exists():
        assert dest.read_text() == txt
    else:
        dest.write_text(txt)
    print(name, len(lines), flush=True)


conflicts = []
for file in sorted(root.glob("pairs-*.txt")):
    for line in file.read_text().splitlines():
        fields = line.split()
        conflicts.extend([fields[0], fields[3]])
for file in sorted(root.glob("cycles-*.txt")):
    for line in file.read_text().splitlines():
        conflicts.extend(line.split()[::3])
solve("conflict", conflicts)
solve("family", (s.split()[2] for s in (root / "paths.txt").read_text().splitlines()))

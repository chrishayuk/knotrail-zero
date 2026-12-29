"""Pin autonomous inputs and every tested player before consulting the referee."""

from hashlib import sha256
from pathlib import Path

root = Path("results/objectives")
lab = Path("work/objectives")


def write(name, files):
    data = "".join(f"{sha256(p.read_bytes()).hexdigest()}  {p}\n" for p in files)
    path = root / name
    if path.exists():
        assert path.read_text() == data
    else:
        path.write_text(data)


models = sorted(root.glob("*.model"))
assert len(models) == 78
for p in models:
    _, width, seed, stage = p.stem.split("-")
    structure = (
        Path("results/championship/direct.model")
        if width == "480"
        else Path(f"results/structure/structural-{seed}.model")
    )

    def vocab(m):
        return [r.split()[2:] for r in m.read_text().splitlines()[1:]]

    assert vocab(p) == vocab(structure)
write(
    "students.sha256",
    [Path("results/championship/direct.model"), *models, root / "openings.txt"],
)
write("evidence.sha256", [lab / f"q-{s}.txt" for s in range(301001, 301004)])

"""Export four real branch choices and a legal refuting continuation for each."""

from replicate import measure
from players import (
    load,
    out,
    replay,
    parents,
    offers,
    advance,
    moves,
    outcome,
    sign,
    vote,
)
import json
from pathlib import Path


def fixture(name, r):
    root = tuple(bytes.fromhex(r["root"]))
    board = replay("o", root)
    data = measure(board, root, parents)
    assert data["proofs"] == r["proofs"][:2]
    margins = [ms[:8] for ms in data["margins"]]
    assert [sum(map(sign, m)) for m in margins] == [r["x"][0], r["x"][5]]
    guarantees = [v for v, _ in data["proofs"]]
    assert sum(guarantees) == 1
    losing = guarantees.index(0)

    def find(b, p, side):
        legal = moves("o", b)
        if not legal:
            return [] if outcome("o", b) != side else None
        options = legal if side < 0 else [offers(b, p)[losing]]
        for a in options:
            result = find(advance("o", b, a), p + (a,), -side)
            if result is not None:
                return [a] + result

    line = find(board, root, 1)
    b, p = board, root
    steps = []
    for j, a in enumerate(line):
        choices = offers(b, p) if j % 2 == 0 else None
        steps.append(
            dict(
                board=b if j % 2 == 0 else b.translate(str.maketrans("BW", "WB")),
                choices=choices,
                played=a,
            )
        )
        if choices and choices[0] != choices[1]:
            break
        b = advance("o", b, a)
        p += (a,)
    assert choices and choices[0] != choices[1]
    learned = [
        vote(h["fits"]["path"]["model"], r["x"])
        for h in load(out / "frozen.json")["models"]
    ]
    return dict(
        name=name,
        margins=margins,
        win=guarantees,
        steps=steps,
        line=line,
        learned=learned,
    )


if __name__ == "__main__":
    rows = load(out / "diagnostic.gz") + [load(out / "first.gz")[1970]]
    data = [fixture(str(i), r) for i, r in zip([63, 98, 111, 1970], rows)]
    path = Path(__file__).parent
    (path / "Coexistence.html").write_text(
        (path / "template.html.in")
        .read_text()
        .replace("/*FIXTURES*/[]", json.dumps(data, separators=(",", ":")))
    )
    for f in data:
        print(f["name"], f["line"], f["steps"][-1]["choices"])

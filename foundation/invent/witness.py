"""Standard-library verification of the frozen Connect Four repair."""

from audit import load, out
import json


def win(path):
    cells = {}
    for j, x in enumerate(path):
        y = sum(c == x for c, _ in cells)
        assert 0 <= x < 7 and y < 6
        cells[x, y] = j % 2
        for a, b in [(0, 1), (1, 0), (1, 1), (1, -1)]:
            if any(
                all(cells.get((x + a * k, y + b * k)) == j % 2 for k in range(i, i + 4))
                for i in range(-3, 1)
            ):
                assert j == len(path) - 1
                return True
    return False


def examples():
    ids = load(out / "rep-index.json")[0]
    rows = [r for i in range(8, 12) for r in load(out / f"rep{i:02}.gz")]
    examples = []
    for i, r in enumerate(rows):
        before, after, a, b = [
            r["results"][ids[k]] for k in ("before", "all", "A", "B")
        ]
        assert after == a
        if before[1] == after[1]:
            continue
        p = bytes.fromhex(r["root"])
        assert len(p) == 36 and not win(p)
        x, y = bytes.fromhex(before[0])[0], bytes.fromhex(after[0])[0]
        assert x == bytes.fromhex(b[0])[0] and p.count(x) > 3
        assert (
            not before[1]
            and after[1]
            and not win(p + bytes([x]))
            and win(p + bytes([y]))
        )
        examples.append(dict(index=i, root=list(p), old=x, new=y))
    return examples


if __name__ == "__main__":
    cases = examples()
    print("Direct A wins immediately on", len(cases), "of", len(cases), "recoveries")
    print(cases[0])

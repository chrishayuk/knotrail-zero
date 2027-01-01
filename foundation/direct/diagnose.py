"""Assessment-only subprocess. No shared input with the teaching process."""

import sys, os, subprocess, json, gzip
from pathlib import Path
from collections import Counter

sys.path.insert(0, "foundation/rc2")
from examine import rival, moves, base, replay, play, read, save, Z

dest = Path("foundation/direct/results")


def scan():
    path = dest / "past.gz"
    if path.exists():
        return read(path)
    records = []
    with rival() as opponent:
        for panel in range(2):
            starts = read(Z / f"c-test{panel}.gz")
            idx = read(Z / "c-alias.json")[0]["A"]
            for i in range(0, 64, 16):
                for p, (game, _) in zip(
                    starts[i : i + 16], read(Z / f"c-exam{panel}-{i}.gz"), strict=True
                ):
                    for seat, (seq, y, _) in enumerate(game[idx]):
                        line = "".join(str(z) for z in bytes.fromhex(p))
                        s = replay(p)
                        for ply, m in enumerate(bytes.fromhex(seq)):
                            a = base(s)
                            z = opponent(line)
                            b = max(moves(s), key=z.__getitem__)
                            assert m == (a if ply % 2 == seat else b)

                            def wins(s):
                                return [
                                    col
                                    for col in moves(s)
                                    if not moves(play(s, col))
                                    and play(s, col)[1].bit_count() >= 4
                                    and __import__("common").margin(play(s, col)) == -1
                                ]

                            records.append(
                                [line, a, b, ply % 2 == seat, y, wins(s), wins(s[::-1])]
                            )
                            line += str(m)
                            s = play(s, m)
    q = sorted({t[0] for t in records})
    asks = ["".join(str(int(c) + 1) for c in p) for p in q]
    book = Path(os.getenv("DIRECT_BOOK", "../../work/crossover/7x6.book"))
    raw = subprocess.check_output(
        ["work/rc2/pons", "-a", "-w", "-b", book],
        input="\n".join(asks) + "\n",
        text=True,
        timeout=270,
    )
    scored = {}
    for line, p, want in zip(raw.splitlines(), q, asks, strict=True):
        pos, *vals = line.split()
        assert pos == want and len(vals) == 7
        scored[p] = [
            None if v == "-1000" else (int(v) > 0) - (int(v) < 0) for v in vals
        ]
    data = [r + [scored[r[0]]] for r in records]
    save(path, data)
    return data


if __name__ == "__main__":
    data = scan()
    summary = []
    for lo, hi in [(6, 7), (8, 13), (14, 19), (20, 25), (26, 41), (6, 41)]:
        v = Counter()
        for line, a, b, us, y, win, threat, s in data:
            if not lo <= len(line) <= hi:
                continue
            best = max(z for z in s if z != None)
            v["n"] += 1
            v["different"] += a != b
            v["onlyA"] += s[a] == best and s[b] != best
            v["onlyNet"] += s[b] == best and s[a] != best
            for m, name in [(a, "zero"), (b, "net")]:
                if s[m] < best:
                    v[name] += 1
                    if win:
                        v[name + "-immediate"] += 1
                    elif threat:
                        v[name + "-block"] += 1
                    if best == 1:
                        v[name + "-lostWin"] += 1
                if us and name == "zero" and s[a] == 1 and y <= 0:
                    v["A-win-class-eventually-missed"] += 1
        summary.append([lo, hi, v])
    print(summary)
    save(dest / "past.json", summary)

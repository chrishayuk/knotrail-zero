"""Post-freeze assessment only. No new proposals or weight updates."""

from trial import *
from collections import Counter


def paths():
    d = read(Z2 / "screen.gz")
    for root, pair in zip(d["roots"], d["games"][0]["new"], strict=True):
        for seat, (suffix, result) in enumerate(pair):
            for j, c in enumerate(suffix):
                if 8 <= j + 6 <= 19:
                    yield [root + suffix[:j], seat == j % 2, int(c), result]


def labels():
    lines = list(paths())
    asks = sorted({r[0] for r in lines})
    conv = lambda x: "".join(str(int(i) + 1) for i in x)
    lookup = {}
    book = Path(os.getenv("DIRECT_BOOK", "../../work/crossover/7x6.book"))
    for i in range(0, len(asks), 512):
        batch = asks[i : i + 512]
        raw = subprocess.check_output(
            ["work/rc2/pons", "-a", "-w", "-b", book],
            input="\n".join(map(conv, batch)) + "\n",
            text=True,
            timeout=270,
        )
        for p, line in zip(batch, raw.splitlines(), strict=True):
            path, *vals = line.split()
            assert path == conv(p) and len(vals) == 7
            lookup[p] = [None if v == "-1000" else sign(int(v)) for v in vals]
    return [z + [lookup[z[0]]] for z in lines]


def summary(rows):
    s = {}
    for j in range(1, len(rows[0][1])):
        name = j
        t = Counter()
        for best, v in rows:
            b, a = v[0], v[j]
            t["n"] += 1
            t["correct"] += a == best
            t["old"] += b == best
            t["repaired"] += a == best != b
            t["spoiled"] += a != best == b
        s[str(name)] = t
    return s


if __name__ == "__main__":
    frozen = Z2 / "positions.gz"
    exam = read(frozen) if frozen.exists() else labels()
    save(frozen, exam)
    exact = read(R / "labels.gz")
    historical = []
    for h in range(6):
        with player(V / f"player{h}", read(Z2 / f"pin{h}.gz")["pin"]) as (
            candidate,
            base1,
            cold,
        ):
            moveset = [candidate(unpack(p), None) for p, t, m, s in exact]
            for i, (p, t, m, s) in enumerate(exact):
                if not h:
                    historical.append([max(z for z in s if z != None), [s[m[0]]]])
                if not 8 <= len(p) // 2 <= 19:
                    assert moveset[i] == m[h + 1]
                historical[i][1].extend([s[m[h + 1]], s[moveset[i]]])
            save(Z2 / f"actions{h}.gz", moveset)
    names = [
        "old",
        "blend",
        "a",
        "b",
        "plain",
        "small",
        "middle",
        "large",
        "pair",
        "strict",
        "ensemble-pair",
    ]
    bank, plans = lab(0, names)
    outcomes = []
    details = []
    for p, turn, c, y, s in exam:
        a = base(replay(pack(p)))
        choices = [decide(bank, plans[k], p, a) for k in names]
        if turn:
            assert choices[1] == c
        outcomes.append([max(z for z in s if z != None), [s[j] for j in choices]])
        details.append(choices)
    save(Z2 / "detail.gz", details)
    out = dict(
        historical=summary(historical), diagnostic=summary(outcomes), names=names
    )
    print(out, flush=True)
    save(Z2 / "errors.json", out)

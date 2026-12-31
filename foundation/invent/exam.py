"""Complete games and all-reply certificates. Frozen candidates only."""

from arena_data import (
    w,
    load,
    write,
    digest,
    out,
    choice,
    offer,
    exclude,
    roots,
    sample,
    Random,
)
from transfer import vote
from learn import truth
import time, sys


def players(g):
    book = load(out / "frozen.json")
    assert (
        digest(book)
        == "4bf6e073546960fc4a8af15a855110077ac8e144c5b56cec61cbacecda053af8"
    )
    return bank_for(book["specs"][g])


def bank_for(specs):
    unique = {}
    aliases = []
    for s in specs:
        row = {}
        for arm in [*s["arms"], "growth", "A", "B"]:
            if arm in ("A", "B"):
                key = arm
            else:
                override = s["grow"]["override"] if arm == "growth" else None
                table = truth(s["arms"].get(arm))
                pattern = tuple(table[k] for k in s["range"])
                if not override and len(set(pattern)) == 1:
                    key = "AB"[pattern[0]]
                else:
                    key = digest([s["model"], s["branches"], pattern, override])
            if key not in unique:
                unique[key] = (len(unique), s, arm)
            row[arm] = unique[key][0]
        aliases.append(row)
    return aliases, [(s, a) for _, s, a in unique.values()]


def panel(g):
    seen = exclude(g) | roots(g, g)
    if g == "o":
        seen.update(roots("source", g))
    rng = Random(917101 + int(g == "c"))
    return [
        sample(g, rng, seen, 8 + 8 * (i % 2) if i < 256 else "end") for i in range(384)
    ]


def decide(g, s, a, b, p, spent, once):
    if spent or a == "A":
        return choice(g, b, p, 0), spent
    actions, x = offer(g, b, p)
    if x is None:
        return actions[0], False
    return actions[vote(s, x, a)], once


def play(g, s, a, root, b, once, seat):
    p = root
    spent = False
    while w.moves(g, b):
        if (len(p) - len(root)) % 2 == seat:
            m, spent = decide(g, s, a, b, p, spent, once)
        else:
            m = choice(g, b, p, 0)
        b = w.advance(g, b, m)
        p = p + (m,)
    return [
        bytes(p[len(root) :]).hex(),
        (-1) ** (len(p) - len(root) - seat) * w.outcome(g, b),
    ]


def certify(g, s, a, p, b, once):
    seq = []

    def visit(p, b, us, spent):
        opts = w.moves(g, b)
        if not opts:
            return w.outcome(g, b) == (1 if us else -1)
        if us:
            m, spent = decide(g, s, a, b, p, spent, once)
            seq.append(m)
            return visit(p + (m,), w.advance(g, b, m), False, spent)
        return all(visit(p + (m,), w.advance(g, b, m), True, spent) for m in opts)

    win = visit(p, b, True, False)
    return [bytes(seq).hex(), int(win)]


def run(g):
    aliases, bank = players(g)
    info = dict(
        aliases=aliases, policies=[[s["cue"], s["history"], a] for s, a in bank]
    )
    pop = panel(g)
    print(g, len(bank), "unique", flush=True)
    for i in range(12):
        path = out / f"{g}-play{i:02}.gz"
        rows = []
        for p, b in pop[i * 32 : i * 32 + 32]:
            row = dict(root=bytes(p).hex())
            for mode in ["once", "repeat"]:
                once = mode == "once"
                row[mode] = [
                    (
                        [play(g, s, a, p, b, once, seat) for seat in (0, 1)]
                        if i < 8
                        else certify(g, s, a, p, b, once)
                    )
                    for s, a in bank
                ]
            rows.append(row)
        write(path, rows)
        print(g, i, digest(rows)[:10], choice.cache_info().misses, flush=True)
    write(out / f"{g}-index.json", info)


if __name__ == "__main__":
    for g in sys.argv[1] if len(sys.argv) > 1 else "oc":
        run(g)

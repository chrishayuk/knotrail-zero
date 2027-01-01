"""Independently run a sample under all four permissions from logged roots."""

from generate import load, out, models, write
from seeds import new_programs
from permission_scores import final
from matches import choice, direct
from world import replay, advance, moves, outcome
from base import candidate


def trial(root, entries, seat, mask):
    p = tuple(bytes.fromhex(root))
    b = replay("o", p)
    offers = []
    while legal := moves("o", b):
        if len(legal) == 1:
            m = legal[0]
        elif len(p) % 2 != seat or len(offers) >= 2 or not 16 <= b.count(".") <= 40:
            m = direct("o", b, p, 0)
        else:
            pair, x = choice(b, p)
            m = pair[0]
            if candidate(dict(entries=entries), x):
                if (mask >> len(offers)) & 1:
                    m = pair[1]
                offers.append(len(p))
        b = advance("o", b, m)
        p += (m,)
    return [
        bytes(p).hex(),
        outcome("o", b) * (-1) ** (len(p) + seat),
        *(offers + [-1, -1])[:2],
    ]


if __name__ == "__main__":
    old, _ = models()
    programs = [old[i] for i in final] + new_programs()[1:7]
    count = 0
    for j in [9, 10]:
        rows = load(out / f"feedback{j}.gz")
        for i, prog in enumerate(programs):
            root, groups = rows[i]
            for seat in (0, 1):
                for mask in range(4):
                    assert trial(root, prog, seat, mask) == groups[i][seat][mask]
                    count += 1
    write(out / "feedback-live.json", dict(games=count))
    print(count, "live factorial paths matched")

"""Generate autonomous evidence. No exact outcomes against exhaustive defences."""

from players import (
    sign,
    playout,
    draw,
    offers,
    context,
    probe,
    key,
    forbidden,
    Random,
    sha256,
    write,
    out,
)
import json


def row(rng, b, p, actions, features):
    y = []
    for opponent in range(6):
        seed = rng.getrandbits(64)
        y.extend(sign(playout(b, p, k, opponent, seed)) for k in (0, 1))
    return dict(id=bytes(p).hex(), actions=actions, features=features, outcomes=y)


def collect(rng, seen, n):
    data = {k: [] for k in ["cheap", "path", "context"]}
    for _ in range(n):
        p, b = draw(rng, seen)
        a = offers(b, p)
        cheap = row(rng, b, p, [0, 1], context("o", b, p, a))
        data["cheap"].append(cheap)
        data["path"].append(dict(cheap, features=probe(b, p)))
        # First disagreement along one independent, random-opponent trajectory.
        visits = []
        playout(b, p, 0, 2, rng.getrandbits(64), visits)
        if visits:
            s, t = visits[0]
            if t != p:
                ident = key("o", s)
                assert ident not in seen
                seen.add(ident)
            pair = offers(s, t)
            data["context"].append(row(rng, s, t, list(pair), context("o", s, t, pair)))
    return data


if __name__ == "__main__":
    seen = forbidden()
    for h in range(3):
        seed = 919100 + h
        rng = Random(seed)
        panels = {}
        for part, n in [("discovery", 512), ("qualification", 256)]:
            for kind, rows in collect(rng, seen, n).items():
                digest = sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
                panels.setdefault(kind, {})[part] = dict(
                    game="Othello", rows=rows, source=f"{seed}/{kind}/{part}@{digest}"
                )
                print(seed, part, kind, len(rows), flush=True)
        write(out / f"teach{h}.gz", panels)

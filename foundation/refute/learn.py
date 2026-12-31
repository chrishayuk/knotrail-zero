"""Opponent learning via sampled continuations only. No exam/proof imports."""

from paths import previous, out, history, digest, compile_program, action
from players import (
    Random,
    load,
    write,
    replay,
    advance,
    context,
    moves,
    outcome,
    sha256,
)
from fit import fit


def finish(s, p, m, seed):
    s = advance("o", s, m)
    p += (m,)
    rng = Random(seed)
    side = 1
    while legal := moves("o", s):
        a = action(s, p, 0) if side == 1 else rng.choice(legal)
        s = advance("o", s, a)
        p += (a,)
        side = -side
    return int(side * outcome("o", s) <= 0)


def generate(roots, rng, source):
    rows = []
    for root in roots:
        p = tuple(bytes.fromhex(root["id"]))
        s = replay("o", p)
        side = 1
        while legal := moves("o", s):
            if side == 1:
                a = action(s, p, 0)
            elif len(legal) == 1:
                a = legal[0]
            else:
                pair = rng.sample(legal, 2)
                y = []
                for _ in range(6):
                    tape = rng.getrandbits(64)
                    y.extend(finish(s, p, m, tape) for m in pair)
                rows.append(
                    dict(
                        id=bytes(p).hex(),
                        actions=pair,
                        features=context("o", s, p, pair),
                        outcomes=y,
                    )
                )
                a = pair[0]
            s = advance("o", s, a)
            p += (a,)
            side = -side
    return dict(game="Othello", source=f"{source}@{digest(rows)}", rows=rows)


def train(h, record):
    teach = previous / f"teach{h}.gz"
    assert sha256(teach.read_bytes()).hexdigest() == record["sha"]
    rng = Random(920100 + h)
    panels = {
        k: generate(data["rows"], rng, f"{h}/{k}")
        for k, data in load(teach)["path"].items()
    }
    write(out / f"replies{h}.gz", panels)
    result = fit(panels)
    local = record["fits"]["context"]["model"]
    print(
        h,
        [len(z["rows"]) for z in panels.values()],
        sum(t["accepted"] for t in result["steps"]),
        flush=True,
    )
    return dict(
        reply=result,
        local=local,
        compiled=compile_program(local),
        root=record["fits"]["cheap"]["model"],
    )


if __name__ == "__main__":
    write(out / "frozen.json", [train(h, r) for h, r in enumerate(history)])

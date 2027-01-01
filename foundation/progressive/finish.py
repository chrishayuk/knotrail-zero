"""Verify a fixed finish against every reply only after all decisions are frozen."""

from protocol import *
from analyse import paired, rows


@lru_cache(50000)
def position(path):
    return replay(path)


@lru_cache(40000)
def verify(s, ours, h):
    chain = chains[h]
    seq = []

    def prove(b, turn):
        if not moves(b):
            return (1 if turn else -1) * margin(b) > 0
        if turn:
            m = pick(b, chain)
            seq.append(m)
            return prove(play(b, m), False)
        return all(prove(play(b, m), True) for m in moves(b))

    ok = prove(s, ours)
    return [bytes(seq).hex(), int(ok)]


def score_panel(k):
    ids = read(R / f"{k}.json")
    panel = list(rows(k))
    names = ["rc", "learned", "512"]
    scores = {a: [] for a in names}
    evidence = []
    early = {a: 0 for a in names}
    for h, indices in enumerate(ids):
        cases = []
        for a in names:
            scores[a].append([])
        for j, r in enumerate(panel):
            if j % 64 == 0:
                guard()
            for a in names:
                group = []
                for seat, d in enumerate(r["seats"]):
                    record, w, _ = d["games"][indices[a]]
                    trail = bytes.fromhex(record)
                    n = 0
                    e = 60 - len(r["root"]) // 2
                    while e > 6 and n < len(trail):
                        e -= int(trail[n] != 64)
                        n += 1
                    stem = r["root"] + trail[:n].hex()
                    s = position(stem)
                    ours = n % 2 == seat
                    assert empty(s) == e and (e == 6 or not moves(s))
                    early[a] += int(e > 6)
                    stream, y = verify(s, ours, h)
                    assert not y or w == 1
                    cases.append([stem, int(ours), stream, y])
                    group.append(2 * y - 1)
                scores[a][-1].append(group)
        evidence.append(cases)
    save(R / f"{k}-proof.gz", evidence)
    result = dict(
        early=early,
        wins={
            a: sum(m == 1 for h in v for p in h for m in p) for a, v in scores.items()
        },
        changes={a: paired(scores[a], scores["rc"]) for a in names[1:]},
    )
    save(R / f"{k}-finish.json", result)
    print(k, result, flush=True)


if __name__ == "__main__":
    chains = [frozen(h, 6) for h in range(6)]
    for k in ["one", "two"]:
        score_panel(k)

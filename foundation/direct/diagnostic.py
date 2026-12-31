"""Retrospective exact decisions and all-reply verification, entirely post-freeze."""

from freeze import *


def proof(root, model):
    trace = []

    def win(line, s, turn):
        if not moves(s):
            return margin(s) * turn > 0
        if turn > 0:
            m = model(line, s)
            trace.append(m)
            if len(trace) > 100000:
                raise OverflowError
            return win(line + str(m), play(s, m), -1)
        return all(win(line + str(m), play(s, m), 1) for m in moves(s))

    try:
        ok = win(unpack(root), replay(root), 1)
        return [bytes(trace).hex(), int(ok)]
    except OverflowError:
        return [None, None]


if __name__ == "__main__":
    models = [frozen(h) for h in range(6)]
    archive = read(Z / "c-old.gz")
    prior = archive["aliases"][0]["A"]
    data = []
    train = set()
    for h in range(6):
        batch = U / f"deep{h}.txt"
        assert sha(batch) == read(R / f"fit{h}.gz")["records"][0]["definition"]["tape"]
        train.update(group(v.split()[0]) for v in batch.read_text().splitlines())
    for root, decisions, values, *_ in archive["rows"]:
        line = unpack(root)
        s = replay(root)
        assert base(s) == decisions[prior]
        data.append(
            [
                root,
                group(line) in train,
                [base(s)] + [f(line, s) for f in models],
                values,
            ]
        )
    save(R / "labels.gz", data)
    print("old", len(data), sum(x[1] for x in data), flush=True)
    tests = read(Z / "c-proof.gz")
    rows = []
    for p, rec in tests["rows"]:
        rows.append(
            [p, [rec[tests["aliases"][0]["A"]]] + [proof(p, f) for f in models]]
        )
    save(R / "proof.gz", rows)
    print("guarantees", [sum(v[k][1] == 1 for p, v in rows) for k in range(7)])

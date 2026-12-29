"""Assess the scope of learned persistence predicates on a fifth stream."""

import gzip
import json
import numpy as np
from persistence import learn, features, stream
from compare import folder, write, table, flipped


def predict(data, known, rules):
    masks, labels, bad, _ = features(data, known, True)
    active = np.zeros_like(bad)
    for clause in rules:
        active |= np.logical_and.reduce([masks[labels.index(p)] for p in clause])
    result = np.zeros_like(data[1])
    result[(data[0] != 0) & ~known] = active
    return result


def counterexample(data, idx, a):
    path = [
        x
        for x in gzip.decompress((folder / "random-672005.gz").read_bytes())
        .decode()
        .splitlines()
        if len(x) >= 96
    ][idx]
    board = {28: 1, 35: 1, 27: -1, 36: -1}
    for j in range(len(path) // 2):
        pair = path[2 * j : 2 * j + 2]
        if pair != "--":
            move = int(pair, 16)
            side = (-1) ** j
            for m in flipped(board, side, move) + [move]:
                board[m] = side
        if j == 31:
            assert [board.get(i, 0) for i in range(64)] == data[0][idx].tolist()
        if j >= 32 and board[a] != data[0][idx, a]:
            return dict(
                snapshot=path[:64], line=path[64 : 2 * j + 2], square=int(a), turn=j + 1
            )
    raise AssertionError


def main():
    programs = []
    for p in json.loads((folder / "persistence.json").read_text()):
        if not p["links"]:
            continue
        train = stream(p["seed"])
        base = np.isin(np.arange(64), p["sites"])
        known = base | predict(train, base, p["rules"])
        second = learn(train, known, True)
        programs.append(
            dict(seed=p["seed"], base=p["sites"], first=p["rules"], second=second)
        )
    write(folder / "layers.json", (json.dumps(programs, indent=1) + "\n").encode())
    fresh = stream(672005)
    b, y = fresh
    rows = []
    witness = None
    for p in programs:
        base = (b != 0) & np.isin(np.arange(64), p["base"])
        first = predict(fresh, base, p["first"])
        known = base | first
        second = predict(fresh, known, p["second"])
        naive = predict(fresh, known, p["first"])
        for key, mask in [
            ("sites", base),
            ("first", first),
            ("blind", naive),
            ("learned", second),
        ]:
            rows.append(
                [
                    p["seed"],
                    key,
                    len(b),
                    mask.any(axis=1).sum(),
                    mask.sum(),
                    (mask & y).sum(),
                    (mask & y).any(axis=1).sum(),
                ]
            )
        if witness is None and (naive & y).any():
            i, a = np.argwhere(naive & y)[0]
            witness = counterexample(fresh, i, a)
            witness.update(
                known=np.flatnonzero(known[i]).tolist(),
                first=np.flatnonzero(first[i]).tolist(),
                blind=np.flatnonzero(naive[i]).tolist(),
                second=np.flatnonzero(second[i]).tolist(),
            )
    table(
        "extension.csv",
        "seed stage eligible_games exposed_games predictions changes games_with_changes",
        rows,
    )
    write(
        folder / "counterexample.json", (json.dumps(witness, indent=1) + "\n").encode()
    )


if __name__ == "__main__":
    main()

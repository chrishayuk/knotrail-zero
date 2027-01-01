"""Replay actual exposure set with both scoring functions on the same boards."""

from collections import Counter
import numpy as np
import csv
import gzip
import json
from base import util, out, table, store
from games import capture, initial
from mine import codebook, layers
from portable import scores, rules, marks
from assess import infer
from transfer import coords, bit


def top(z):
    return set(np.flatnonzero(z == z.max()).tolist())


def main():
    rows = []
    example = None
    for k in range(3):
        book = codebook(util.programs[k])
        events = {}
        with gzip.open(out / f"oracle-{k}.gz", "rt") as f:
            for tag, *row in csv.reader(f):
                if tag == "turn":
                    key, seat, t, left, c, hits, n, *_ = map(int, row)
                    events[key, seat, t] = (c, hits, n)
        totals = Counter()
        with gzip.open(util.out / f"impact-{k}.gz", "rt") as f:
            for key, arm, seat, z, path in csv.reader(f):
                if arm != "5":
                    continue
                b = initial(8)
                for j, a in enumerate(bytes.fromhex(path)):
                    event = (int(key), int(seat), j - 16)
                    if event in events:
                        c, hits, n = events.pop(event)
                        ms = [i for i in range(64) if capture(b, 8, i, 1)]
                        seq = infer(b, layers(b, book)["links"], rules)
                        one = seq[1]
                        full = seq[-1]
                        delta = one ^ full
                        assert delta.bit_count() == n
                        independent = marks(b, 8)[-1]
                        short = scores(k, 8, b, 1, ms, one)
                        long = scores(k, 8, b, 1, ms, full)
                        ds = long - short
                        moves = top(short) != top(long)
                        totals.update(
                            dict(
                                events=1,
                                old=c >= 3,
                                score=int(np.ptp(ds) > 1e-12),
                                new=moves,
                                disjoint=not top(short) & top(long),
                                both=c >= 3 and moves,
                                remote=hits == 0 and moves,
                                seed_difference=full != independent,
                            )
                        )
                        if (
                            example is None
                            and hits == 0
                            and not top(short) & top(long)
                            and independent == full
                            and len(top(short)) == len(top(long)) == 1
                        ):
                            example = dict(
                                k=k,
                                key=key,
                                seat=seat,
                                t=j - 16,
                                prefix=path[: j * 2],
                                mine=coords(bit(p for p in b if b[p] == 1), 8),
                                theirs=coords(bit(p for p in b if b[p] == -1), 8),
                                new_marks=coords(delta, 8),
                                scores=dict(zip(coords(bit(ms), 8), zip(short, long))),
                            )
                    if a != 64:
                        inv = capture(b, 8, a, 1)
                        assert inv
                        b.update(dict.fromkeys([a, *inv], 1))
                    b = {p: -v for p, v in b.items()}
        assert not events and totals["score"] >= totals["new"]
        keys = "events old score new disjoint both remote seed_difference"
        rows.append([k, *[int(totals[q]) for q in keys.split()]])
        print(rows[-1], flush=True)
    assert sum(r[1] for r in rows) == 4858 and sum(r[2] for r in rows) == 286
    table("readout.csv", "k " + keys, rows)
    if example:
        store("example.json", json.dumps(example, indent=1) + "\n")


if __name__ == "__main__":
    main()

"""Private teacher panel assessment. No acquisition or competitive authority."""

from mine import *
from collections import Counter
import itertools

kernel = ct.CDLL(str(J / "static.lib")).invoke
kernel.argtypes = [ct.c_char_p, ct.c_int, ct.c_int, ct.POINTER(ct.c_int)]
kernel.restype = ct.c_uint64
universe = sorted(
    {canonical(a, b, c) for a, b, c in itertools.product(range(7), repeat=3)}
)
assert len(universe) == 64


def addresses(calls):
    for c in calls:
        assert c["body"] == [
            "safe_landing",
            "sole_demand",
            "unanswered",
            "double_finish",
        ]
    return [tuple(c["offset"]) for c in calls]


def active(p, keys):
    coded = (ct.c_int * (len(keys) * 2))(*(z for k in keys for z in k))
    matches = []
    for a in moves(replay(pack(p))):
        flags = kernel(p.encode(), a, len(keys), coded)
        while flags:
            x = flags & -flags
            matches.append((a, keys[x.bit_length() - 1]))
            flags -= x
    return matches


def proposals(old, uses):
    order = (3, 2, 4, 1, 5, 0, 6)
    return (
        old
        if not uses or any(i == old for i, k in uses)
        else min((i for i, k in uses), key=order.index)
    )


def tally(rows, matched, keys):
    c = Counter()
    for (p, a), hits in zip(rows, matched, strict=True):
        valid = [(m, k) for m, k in hits if k in keys]
        m = proposals(a, valid)
        y = grade[p][0]
        c["active"] += bool(valid)
        c["calls"] += len(valid)
        c["changed"] += a != m
        c["won"] += y[a] < 1 == y[m]
        c["lost"] += y[a] == 1 > y[m]
        c["fixed"] += y[a] == -1 and y[m] == 1
    return dict(c)


def audit(h, rows, matched):
    r = read(L / f"fragment{h}.gz")
    db = path(h, "fragment")
    exp = command("export", db, r["pin"])
    assert exp["fragment"] == r["calls"]
    keys = addresses(exp["fragment"])
    assert set(keys) <= set(universe)
    rng = Random(99950 + h)
    null = []
    for _ in range(100):
        null.append(tally(rows, matched, set(rng.sample(universe, len(keys)))))
    permuted = [b for a, b in keys]
    rng.shuffle(permuted)
    shuffled = {canonical(0, a, b) for (a, _), b in zip(keys, permuted)}
    actual = tally(rows, matched, set(keys))
    fired = []
    with pipe([fragment, "base", db, r["pin"]]) as base:
        f = Forest(exp["models"]["old"])
        for (p, a), hits in zip(rows, matched, strict=True):
            assert choose(f.scores(p), int(base(p)[0]), exp["plan"]["fallback"]) == a
            vote = active(p, keys)
            assert sorted(vote) == sorted((m, b) for m, b in hits if b in keys)
            if vote:
                fired.append([p, proposals(a, vote)])

    # Withdraw one application on a disposable branch. All remaining calls survive.
    def changed(c):
        return (
            actual["won"]
            - tally(rows, matched, set(keys) - {tuple(c["offset"])})["won"]
        )

    item = max(r["calls"], key=changed)
    with tempfile.TemporaryDirectory(dir=J) as t:
        import shutil

        dest = Path(t) / "copy"
        shutil.copyfile(db, dest)
        edit = command("mutate", dest, r["pin"], dict(id=item["edge"], kind="remove"))
        withdrawn = command("export", dest, edit["pin"])
        assert withdrawn["fragment"] == [c for c in r["calls"] if c != item]
        assert command("history", dest, r["pin"]) == exp
        assert withdrawn["models"] == exp["models"]
        after = tally(rows, matched, set(addresses(withdrawn["fragment"])))
    return dict(
        acquired=actual,
        random={k: mean(x[k] for x in null) for k in actual},
        shuffled=tally(rows, matched, shuffled),
        withdrawn=after,
        edit=item,
        head=edit,
        decisions=fired,
    )


def panel():
    z = read(O / "teacher.gz")
    return [
        [p + s[:i], int(s[i])]
        for p, pair in zip(z["roots"], z["games"]["direct"])
        for seat, (s, _) in enumerate(pair)
        for i in range(seat, len(s), 2)
    ]


def origins():
    used = set(blocked)
    for h in range(6):
        for tape in read(L / f"tape{h}.gz"):
            for p, *_ in tape:
                used.add(group(p))
        for p, *_ in read(H / f"pool{h}.gz"):
            used.add(group(p))
        for line in (U / f"deep{h}.txt").read_text().splitlines():
            used.add(group(line.split()[0]))
    return used


if __name__ == "__main__":
    grade = read(O / "reached.gz")
    used = origins()
    rows = [(p, a) for p, a in panel() if group(p) not in used]
    matched = [active(p, universe) for p, a in rows]
    bank = [audit(i, rows, matched) for i in range(6)]
    allrules = tally(rows, matched, set(universe))
    write(L / "test.gz", dict(rows=rows, matches=matched, results=bank, all=allrules))
    print("test", len(rows), len(universe), allrules)
    for data in bank:
        print(data["acquired"], data["random"]["won"], data["withdrawn"]["won"])

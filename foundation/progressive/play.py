"""Only predecision state is visible to the policy. The opponent receives the full path."""

from protocol import *

names = ["64", "128", "256", "512", "product", "random", "equal", "priced"]
gates = ["never", "always", "agree", "disagree"] + [
    f"{op}{n}" for n in range(4, 15, 2) for op in ("le", "gt")
]


def allowed(gate, b):
    if gate == "always":
        return True
    if gate == "never":
        return False
    if gate in ("agree", "disagree"):
        return (base(b) == base(b, 0)) == (gate == "agree")
    n = int(gate[2:])
    return (len(moves(b)) <= n) == (gate[:2] == "le")


def make(h, rows):
    # Empty-indexed identifiers are process-local. Receipts persist the original coefficients.
    rc = frozen(h)
    policies = {
        "A": (encode([]), "always"),
        "six": (frozen(h, 6), "always"),
        "rc": (rc, "always"),
    }
    bank = [[register(r["trials"][a]["spec"]) for r in rows] for a in names]

    def layer(indices, permitted):
        return tuple(
            i if not 17 <= e <= 32 or not permitted(e) else indices[(e - 17) // 4]
            for e, i in enumerate(rc)
        )

    for n, indices in zip(names, bank):
        policies[n] = (layer(indices, lambda e: True), "always")
    for hi in range(16, 33):
        policies[f"cut{hi}"] = (layer(bank[3], lambda e: e <= hi), "always")
    for i in range(4):
        policies[f"solo{i}"] = (layer(bank[3], lambda e: (e - 17) // 4 == i), "always")
    policies["private"] = (
        layer(bank[3], lambda e: rows[(e - 17) // 4]["trials"]["512"]["admit"]),
        "always",
    )
    for x in gates:
        policies["when" + x] = (policies["512"][0], x)
    return policies


def armset(h, defs, choices):
    policies = make(h, defs)
    policies["learned"] = policies["cut" + str(choices["cut"])]
    policies["context"] = policies["when" + choices["gate"]]
    policies["scatter"] = (
        tuple(
            k if not 17 <= e <= 32 or e in choices["scatter"] else 0
            for e, k in enumerate(policies["512"][0])
        ),
        "always",
    )
    return policies


def action(s, policy):
    a, gate = policy
    e = empty(s)
    if 17 <= e <= 32 and not allowed(gate, s):
        return base(s)
    return score(s, a[e])


def match(s, seat, policy, rival):
    seq = []
    changed = 0
    while ms := moves(s):
        if len(ms) == 1:
            m = ms[0]
        elif len(seq) % 2 == seat:
            m = action(s, policy)
            if 17 <= empty(s) <= 32:
                changed += int(m != base(s))
        else:
            m = rival(s, bytes(seq))
        assert m in ms
        seq.append(m)
        s = play(s, m)
    return [bytes(seq).hex(), sign(margin(s)) * (-1) ** (len(seq) - seat), changed]


def under_A(b, path):
    return base(b)


def record_band(h, j, labels, paths):
    t = labels["inherited"]["trials"]
    trials = {k: t[k] for k in names[:6]}
    trials.update(
        equal=labels["A"]["trials"]["512"], priced=labels["A"]["trials"]["priced"]
    )
    return dict(band=j, trials=trials, tape=digest(labels), origin=digest(paths))


def develop(h, run):
    # Pin the original Learn grant lineage by digest, marking upstream coverage incomplete.
    parent = read(out / f"o{h}-history.gz")
    first = item(
        dict(
            rc1=prefix(h),
            prior=parent["views"]["inherit"]["pin"],
            history=digest(parent),
        ),
        f"progressive/{h}/teacher",
        execute=True,
        promote=True,
    )
    records = [first]
    defs = []
    for j, paths in enumerate(run["bands"]):
        labels = read(R / f"teach-{h}-{j}.gz")
        d = record_band(h, j, labels, paths)
        defs.append(d)
        # The offer set includes A-labelled alternatives. Only the primary teacher has an RC1 dependence.
        r = item(
            d,
            f"progressive/{h}/{j}",
            origins=[
                digest(p) for p in paths[:512] + paths[640 : 640 + labels["A"]["extra"]]
            ],
            checks=[digest(p) for p in paths[512:640]],
            execute=True,
            promote=False,
        )
        r["promoted"] = [0]
        r["reason"] = (
            "private offer set for trials only; dependencies cover the union of arms"
        )
        records.append(r)
    with tempfile.TemporaryDirectory(dir=X) as tmp:
        private = reopen(Path(tmp) / "private", records)
        trial_defs = [use(r, r["scope"]) for r in private["rows"][1:]]
        assert defs == trial_defs
        ps = make(h, trial_defs)
        candidates = [f"cut{i}" for i in range(16, 33)] + ["when" + x for x in gates]
        totals = {c: [0, 0] for c in candidates}
        games = []
        for i, p in enumerate(run["dev"]):
            if i % 16 == 0:
                guard()
            s = replay(p)
            pairs = []
            for seat in range(2):
                response = {}
                for c in candidates:
                    v = match(s, seat, ps[c], under_A)
                    totals[c][0] += v[1]
                    totals[c][1] += v[2]
                    response[c] = v
                pairs.append(response)
            games.append(pairs)
        cut = max(range(16, 33), key=lambda n: totals["cut" + str(n)][0])
        gate = min(gates, key=lambda x: (-totals["when" + x][0], totals["when" + x][1]))
        chosen = dict(
            cut=cut,
            gate=gate,
            scatter=sorted(Random(961300 + h).sample(range(17, 33), cut - 16)),
        )
        records.append(
            item(
                dict(choice=chosen, receipt=digest(games)),
                f"progressive/{h}/paired",
                parents=range(5),
                origins=[digest(p) for p in run["dev"]],
                checks=[],
                execute=True,
                promote=False,
            )
        )
        records[-1][
            "reason"
        ] = "frozen evaluation only; no authority outside the laboratory"
        final = reopen(Path(tmp) / "final", records)
    save(
        R / f"fit-{h}.gz", dict(records=records, view=final, totals=totals, games=games)
    )
    print(h, chosen, totals["cut16"], totals["cut" + str(cut)], flush=True)


def load_fit(h, check=False):
    data = read(R / f"fit-{h}.gz")
    if check:
        with tempfile.TemporaryDirectory(dir=X) as tmp:
            assert reopen(Path(tmp) / "cold", data["records"]) == data["view"]
    rows = data["view"]["rows"]
    defs = [use(r, r["scope"]) for r in rows]
    assert defs[0]["rc1"] == prefix(h)
    return armset(h, defs[1:5], defs[5]["choice"])


if __name__ == "__main__":
    for h, run in enumerate(read(R / "training.gz")):
        if not (R / f"fit-{h}.gz").exists():
            develop(h, run)
        load_fit(h, True)
    save(R / "frozen.json", [digest(read(R / f"fit-{h}.gz")) for h in range(6)])

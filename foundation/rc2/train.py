"""All choices use an immediate board or supplied move features. No runtime teacher."""

from common import *


def linear(ss, tapes, n, expanded=False):
    if expanded:
        return acquire.fit(ss[:n], [[[z] for z in row] for row in tapes[:n]], "main", 0)
    # Algebraically identical additive estimator without materialising products.
    ns = np.array([len(moves(s)) for s in ss[:n]])
    starts = np.r_[0, np.cumsum(ns)[:-1]]
    x = np.array([r for s in ss[:n] for r in obs(s)], float)
    y = np.array([sign(t) + t / 24 for row in tapes[:n] for p, t in row])
    z = acquire.centered(x, starts, ns)
    y = acquire.centered(y[:, None], starts, ns).ravel()
    scale = np.maximum(1e-5, np.sqrt(np.mean(z * z, axis=0)))
    z /= scale
    w = np.linalg.solve(z.T @ z + 25 * np.eye(z.shape[1]), z.T @ y)
    return [[i, -1, round(float(b / scale[i]), 11)] for i, b in enumerate(w)]


def value(ss, tapes):
    # Destinations in Othello exclude the move location, flip counts and policy votes.
    cols = (
        [1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, *range(18, 26)]
        if disc
        else list(range(26))
    )
    x = np.array([r for s in ss for r in obs(s)], float)[:, cols]
    y = np.array([sign(t) for row in tapes for p, t in row])
    center = x.mean(0)
    scale = np.maximum(1e-5, x.std(0))
    z = (x - center) / scale
    w = np.linalg.solve(z.T @ z + 25 * np.eye(len(cols)), z.T @ (y - y.mean())) / scale
    return dict(
        rule=[[i, -1, round(float(b), 12)] for i, b in zip(cols, w)],
        bias=round(float(y.mean() - center @ w), 12),
    )


def compile_player(defn, rc=None):
    codes = [register(r) for r in defn]

    def choose(s):
        e = empty(s)
        if disc:
            return score(s, codes[int(e > 18)]) if 17 <= e <= 20 else pick(s, rc)
        j = (42 - e - 8) // 6
        return score(s, codes[j]) if 0 <= j < 3 else base(s)

    return choose


def game(s, seat, player, rival, rc=None, once=False, reset=False):
    path = []
    changes = 0
    while ms := moves(s):
        if len(ms) == 1:
            m = ms[0]
        elif len(path) % 2 != seat:
            m = base(s, rival)
        else:
            e = empty(s)
            if reset and e <= 16:
                m = base(s)
            elif once and changes:
                m = pick(s, rc)
            else:
                m = player(s)
            if 17 <= e <= 20 if disc else 8 <= 42 - e <= 25:
                changes += int(m != base(s))
        assert m in ms
        path.append(m)
        s = play(s, m)
    return [bytes(path).hex(), sign(margin(s)) * (-1) ** (len(path) + seat), changes]


def screen(paths, defs, rc=None):
    players = {a: compile_player(d, rc) for a, d in defs.items()}
    log = {a: [] for a in defs}
    for i, p in enumerate(paths):
        s = replay(p)
        for a, player in players.items():
            log[a].append(
                [
                    game(s, seat, player, rival, rc)
                    for rival in [1, 0]
                    for seat in [0, 1]
                ]
            )
    totals = {
        a: [
            sum(t[1] for pair in v for t in pair),
            -sum(t[2] for pair in v for t in pair),
        ]
        for a, v in log.items()
    }
    return dict(log=log, totals=totals)


def register_bank(
    h, registers, origin, definition, parents=(), checks=(), promote=False
):
    rec = item(
        definition,
        f"rc2/{g}/{h}/{len(registers)}",
        origins=[digest(origin[i : i + 64]) for i in range(0, len(origin), 64)],
        checks=[digest(p) for p in checks],
        execute=True,
        promote=promote,
    )
    rec["promoted"] = list(parents)
    rec["reason"] = "private simulation only, ancestral coverage incomplete"
    registers.append(rec)
    return len(registers) - 1


def publish(h, records, defs, private, files, rc=None):
    db = reopen_view(records)
    for i, r in enumerate(db["rows"]):
        assert use(r, records[i]["scope"]) == records[i]["definition"]
        assert r["promote"] == records[i]["promote"]
    data = screen(private, defs, rc)
    totals = data["totals"]
    names = list(defs)

    def best(keys):
        return max(keys, key=lambda a: totals[a])

    choice = best(names)
    if disc:
        selection = best([a for a in names if a.startswith("joint") or a == "rc"])
        defs["joint"] = defs[selection]
    else:
        selection = best([a for a in names if a.startswith("mask") or a == "A"])
        defs["scope"] = defs[selection]
    defs["select"] = defs[choice]
    reg = item(
        dict(bank=defs, choice=choice, scope=selection, screen=digest(data)),
        f"rc2/{g}/{h}/private",
        parents=list(range(len(records))),
        checks=[digest(p) for p in private],
        execute=True,
        promote=False,
    )
    reg["reason"] = "private selection after paired games, no production rights"
    records.append(reg)
    db = reopen_view(records)
    save(
        Z / f"{g}-fit{h}.gz",
        dict(records=records, pin=db["pin"], data=data, files=files),
    )
    print(g, h, choice, selection, flush=True)


def cold(h):
    info = read(Z / f"{g}-fit{h}.gz")
    db = reopen_view(info["records"])
    assert db["pin"] == info["pin"]
    scope = f"rc2/{g}/{h}/private"
    bank = use(db["rows"][-1], scope)
    assert bank["screen"] == digest(info["data"])
    return bank["bank"]


def train_o(h):
    from protocol import frozen, prefix

    rc = frozen(h)
    cohort = read(Z / f"o-train{h}.gz")
    roots = cohort["train"]
    ss = [replay(p) for p in roots]
    early, generic = map(list, zip(*read(Z / f"o-train-lines{h}.gz")))
    defs = {"rc": [None, None]}
    records = []
    register_bank(
        h,
        records,
        [],
        dict(rc=prefix(h), prior=digest(read(out / f"o{h}-history.gz"))),
        promote=True,
    )
    additive = linear(ss, early, 512)
    assert additive == acquire.fit(ss, [[[z] for z in r] for r in early], "linear", 0)
    defs["fixed"] = [additive] * 2
    value_models = {}
    for a, tape in [("destination", early), ("generic", generic)]:
        v = value(ss, tape)
        defs[a] = [v["rule"]] * 2
        value_models[a] = v
    register_bank(
        h,
        records,
        roots,
        dict(value=value_models, linear=additive, paths=digest([early, generic])),
        [0],
        promote=True,
    )

    # Re-estimate on all replies to the first model's later decisions.
    def refit(rule):
        run = compile_player([rule] * 2, rc)
        tape = [label(s, run) for s in ss]
        return linear(ss, tape, 512), tape

    current, tape = refit(additive)
    defs["acquired"] = [current] * 2
    register_bank(
        h,
        records,
        roots,
        dict(acquired=current, paths=digest(tape)),
        [0, 1],
        promote=True,
    )
    # Joint trajectory optimisation across the pair of adjacent layers, including abstention.
    options = [None, additive, current, defs["destination"][0], defs["generic"][0]]
    for i, a in enumerate(options):
        for j, b in enumerate(options):
            if (i, j) != (0, 0):
                defs[f"joint{i}{j}"] = [a, b]
    save(Z / f"o-refit{h}.gz", tape)
    publish(h, records, defs, cohort["private"], dict(tape=digest(tape)), rc)


def train_c(h):
    cohort = read(Z / f"c-train{h}.gz")
    defs = {"A": [None] * 3}
    records = []
    files = []
    for j, ps in enumerate(cohort["bands"]):
        guard()
        ss = [replay(p) for p in ps]
        lines = read(Z / f"c-lines{h}-{j}.gz")
        offers = {}
        for n in (256, 1024, 4096, 16384):
            offers[f"linear{n}"] = linear(ss, lines, n)
            if n <= 4096:
                offers[f"expanded{n}"] = linear(ss, lines, n, True)
        v = value(ss[:4096], lines[:4096])
        offers["value"] = v["rule"]
        for name, rule in offers.items():
            defs.setdefault(name, []).append(rule)
        register_bank(
            h,
            records,
            ps,
            dict(rules=offers, bias=v["bias"], labels=digest(lines)),
            promote=True,
        )
        files.append(digest(lines))
        print("fitted", h, j, flush=True)
    # Same 1024 origins in each phase for the feedback treatments.
    defs["backward"] = [None] * 3
    extra = {}
    for a in ["backward", "deployed", "continuation"]:
        init = defs["linear1024"] if a == "deployed" else defs["backward"]
        if a != "backward":
            defs[a] = [None] * 3
        for j in [2, 1, 0]:
            guard()
            ps = cohort["bands"][j][:1024]
            ss = [replay(p) for p in ps]
            producer = digest(init)
            policy = compile_player(init)
            tape = [label(s, policy) for s in ss]
            extra[f"{a}{j}"] = tape
            v = (
                value(ss, tape)
                if a == "continuation"
                else dict(rule=linear(ss, tape, len(ss)))
            )
            defs[a][j] = v["rule"]
            depends = (
                [0, 1, 2]
                if a == "deployed"
                else (
                    list(range(3, 6))
                    if a == "continuation"
                    else list(range(3, len(records)))
                )
            )
            register_bank(
                h,
                records,
                ps,
                dict(model=v, producer=producer, paths=digest(tape)),
                depends,
                promote=a == "backward",
            )
    for mask in range(1, 8):
        defs["mask" + str(mask)] = [
            t if mask >> j & 1 else None for j, t in enumerate(defs["expanded4096"])
        ]
    save(Z / f"c-refit{h}.gz", extra)
    publish(h, records, defs, cohort["private"], files)


if __name__ == "__main__":
    for h in range(6):
        if (Z / f"{g}-fit{h}.gz").exists():
            continue
        start = time.process_time()
        (train_o if disc else train_c)(h)
        print("fit CPU", h, time.process_time() - start, flush=True)

from taclib import *


def acquire(h):
    samples = bank("mined" + str(h))
    labels = {p: v for tape in read(L / f"tape{h}.gz") for p, v, *_ in tape}
    usage = defaultdict(set)
    errors = defaultdict(set)
    certain = defaultdict(set)
    links = Counter()
    tails = Counter()
    for p, a, rows in samples:
        src = group(p[:6])
        bad = {int(s[0]) for s in rows if len(s) % 2 == 0}
        good = {int(s[0]) for s in rows if len(s) % 2}
        assert not bad & good
        for s in rows:
            token = normal(s)
            usage[token].add(src)
            if int(s[0]) == a if len(s) % 2 == 0 else a not in good:
                if a in bad and good:
                    certain[token].add(src)
                if a in bad or labels[p][a] < max(labels[p]):
                    errors[token].add(src)
            w = s if len(s) % 2 else s[1:]
            for j in range(0, len(w), 2):
                tails[normal(w[j:])] += 1
                if j + 2 < len(w):
                    links[normal(w[j : j + 3])] += 1
    selected = Counter()
    rng = Random(490811 + h)
    for parity in (0, 1):
        options = sorted(
            (k for k in usage if len(k) % 2 == parity),
            key=lambda k: (-len(usage[k]), len(k), k),
        )
        top = sorted(options, key=lambda k: (-len(certain[k]), -len(errors[k])))
        n = min(96, len(options))
        for flag, keys in [(1, top[:n]), (2, options[:n]), (4, rng.sample(options, n))]:
            for k in keys:
                selected[k] |= flag
    # New typed expressions combine recurrent forcing links with mined tails.
    extra = Counter()
    for (o, b, n), u in links.most_common(32):
        for tail, v in tails.most_common(128):
            if len(tail) < 3 or len(tail) > 7:
                continue
            for sign in (-1, 1):
                x = normal((0, b) + tuple(n + sign * c for c in tail))
                if x not in usage and x not in tails and max(x) - min(x) <= 6:
                    extra[x] = u * v
    for k, n in extra.most_common(96):
        selected[k] |= 8
    rules = [
        [list(k), v]
        for k, v in sorted(selected.items(), key=lambda t: (len(t[0]), t[0]))
    ]
    src = call("export", V / "museum", basepin())
    m = dict(
        anchor=basepin(),
        h=h,
        inputs=digest(read(L / f"tape{h}.gz")),
        arguments=digest(samples),
        selection=digest(rules),
        code=[
            hashfile(P / n)
            for n in ["extract.cpp", "learn.py", "program.rs", "freeze.py", "build.py"]
        ],
    )
    inputs = dict(
        tables=fallback(),
        plan=src["plan"],
        models=src["models"],
        manifest=digest(m),
        sources=[m["anchor"], m["inputs"], m["arguments"]]
        + sorted(set(str(group(p[:6])) for p in labels)),
        checks=[],
        rules=rules,
    )
    db = W / f"{h}.db"
    if not db.exists():
        pin = subprocess.check_output(
            [binary, "install", db], input=json.dumps(inputs), text=True
        ).strip()
    else:
        pin = bank("pin" + str(h))["pin"]
    e = op("export", db, pin)
    assert (
        e["models"] == src["models"]
        and [r[:2] for r in e["tactical"]] == rules
        and e["manifest"] == digest(m)
    )
    print(
        h,
        len(usage),
        len(rules),
        Counter(len(k) for k, v in rules if v & 1),
        len(certain),
        len(errors),
        flush=True,
    )
    save3(
        "pin" + str(h),
        dict(
            pin=pin,
            manifest=m,
            rules=digest(e["tactical"]),
            counts=e["counts"],
            uses=e["tactical"],
            unique=len(usage),
            certain=sum(map(bool, certain.values())),
            error=sum(map(bool, errors.values())),
        ),
    )


if __name__ == "__main__":
    for i in range(6):
        acquire(i)

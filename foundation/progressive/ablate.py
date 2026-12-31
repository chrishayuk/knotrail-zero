"""Fresh opening examination of an exploratory response-source ablation."""

import sys, subprocess
from pathlib import Path
from analyse import paired, effect, get, put

if "--review" not in sys.argv:
    from play import *
else:
    X = Path("work/progressive")
    X.mkdir(parents=True, exist_ok=True)


arms = ["fixed", "uniform", "alternate"]


def fit_all():
    bank = []
    for h, session in enumerate(read(R / "training.gz")):
        records = []
        for j, ps in enumerate(session["bands"]):
            labels = read(R / f"teach-{h}-{j}.gz")["inherited"]
            ss = [replay(p) for p in ps[:512]]
            models = {}
            for a in arms + ["both"]:
                lines = labels["lines"][:512]
                if a != "both":
                    lines = [
                        [
                            [
                                z[
                                    (
                                        0
                                        if a == "fixed"
                                        else 1 if a == "uniform" else (i // 4) % 2
                                    )
                                ]
                            ]
                            * 2
                            for z in v
                        ]
                        for i, v in enumerate(lines)
                    ]
                models[a] = acquire.fit(ss, lines, "linear", 0)
            assert models["both"] == labels["trials"]["512"]["spec"]
            records.append(
                item(
                    dict(
                        models=models, label=digest(labels), teacher=digest(prefix(h))
                    ),
                    f"ablate/{h}/{j}",
                    origins=[digest(p) for p in ps[:512]],
                    execute=True,
                    promote=False,
                )
            )
        with tempfile.TemporaryDirectory(dir=X) as tmp:
            saved = reopen(Path(tmp) / "cold", records)
        bank.append(dict(records=records, pin=saved["pin"]))
        print("refit", h, flush=True)
    save(R / "ablation.gz", bank)


def test():
    bank = read(R / "ablation.gz")
    exam = read(R / "exam.gz")
    seen = excluded()
    for v in read(R / "training.gz"):
        for paths in v["bands"] + [v["dev"]]:
            for p in paths:
                seen.add(key(replay(p)))
    for k, v in exam.items():
        paths = (
            v
            if k != "local"
            else [p for groups in v for group in groups for p in group]
        )
        for p in paths:
            seen.add(key(replay(p)))
    rng = Random(964500)
    starts = [sample(rng, 8 + 8 * (i % 2), seen) for i in range(256)]
    policies = []
    for h, v in enumerate(bank):
        with tempfile.TemporaryDirectory(dir=X) as tmp:
            cold = reopen(Path(tmp) / "audit", v["records"])
        assert cold["pin"] == v["pin"]
        models = [use(r, r["scope"])["models"] for r in cold["rows"]]
        rec = {"rc": (frozen(h), "always")}
        for a in arms + ["both"]:
            c = list(frozen(h))
            for e in range(17, 33):
                c[e] = register(models[(e - 17) // 4][a])
            rec[a] = (tuple(c), "always")
        policies.append(rec)
    for j in range(0, 256, 32):
        guard()
        path = R / f"role-{j}.gz"
        if path.exists():
            assert [r["root"] for r in read(path)] == starts[j : j + 32]
            continue
        rows = []
        for p in starts[j : j + 32]:
            s = replay(p)
            rows.append(
                dict(
                    root=p,
                    arms=[
                        {
                            a: [match(s, seat, policy, under_A) for seat in range(2)]
                            for a, policy in v.items()
                        }
                        for v in policies
                    ],
                )
            )
        save(path, rows)
        print("ablation", j, flush=True)


def review():
    checks = []
    data = {a: [[] for h in range(6)] for a in arms + ["both", "rc"]}
    for j in range(0, 256, 32):
        for r in get(f"role-{j}.gz"):
            checks.append("R " + r["root"])
            for h, v in enumerate(r["arms"]):
                for a, pair in v.items():
                    checks.extend(
                        f"G {p} {y*(-1)**s}" for s, (p, y, _) in enumerate(pair)
                    )
                    data[a][h].append([y for _, y, _ in pair])
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            "foundation/novel/independent.rs",
            "-o",
            X / "ablate",
        ],
        check=True,
    )
    subprocess.run(
        [X / "ablate"], input="\n".join(checks) + "\n", text=True, check=True
    )
    summary = {
        a: dict(
            score=effect([[50 + 25 * sum(z) for z in row] for row in v]),
            both=paired(v, data["both"]),
            rc=paired(v, data["rc"]),
        )
        for a, v in data.items()
    }
    put("ablation.json", summary)
    for a, v in summary.items():
        print(a, v["score"]["openings"], v["both"]["openings"], v["both"]["fits"])


if __name__ == "__main__":
    if "--review" not in sys.argv:
        if not (R / "ablation.gz").exists():
            fit_all()
        test()
    review()

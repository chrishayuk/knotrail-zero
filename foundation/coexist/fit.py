"""Private graph fitting and secondary search priority comparison."""

import subprocess
import tempfile
from players import cycle, scratch, out, load, write, Random, sha256, parents
from pathlib import Path


def fit(panels):
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        db = Path(tmp) / "graph"
        start = pin = cycle.run(db, "begin", data=panels)
        steps = []
        for i in range(10):
            try:
                trial = cycle.run(db, "step")
            except RuntimeError as e:
                if "no improving untried predicate" in str(e):
                    break
                raise
            assert trial["base"] == pin
            pin = trial["revision"]
            steps.append(trial)
        model = cycle.run(db, "export", "o")
        scores = cycle.evaluate(model, panels["qualification"]["rows"])[1]
        assert sum(scores) == sum(
            t["qualification"]["net"] for t in steps if t["accepted"]
        )
        assert cycle.run(db, "export", "o") == model
    return dict(start=start, steps=steps, model=model)


def delta(r):
    y = r["outcomes"]
    return sum(w * (y[2 * i + 1] - y[2 * i]) for i, w in enumerate((2, 2, 1, 1, 1, 1)))


def nominate(rules, rows):
    gains = [
        sum(delta(row) for row in rows if (row["features"][j] > cut) == above)
        for j, cut, above in rules
    ]
    ans = subprocess.check_output(
        [scratch / "nominate"], text=True, input=" ".join(map(str, gains)) + "\n"
    )
    count, index = map(int, ans.split())
    assert count == len(set(rules)) == len(rules)
    assert index == (1 + gains.index(max(gains)) if max(gains) > 0 else 0)
    return dict(
        examined=count,
        rule=rules[index - 1] if index else None,
        gain=max(max(gains), 0),
    )


def priority(panels, h):
    d, q = [panels[k]["rows"] for k in ("discovery", "qualification")]

    def vocabulary(rows):
        return [
            (j, cut, v)
            for j in range(15)
            for cut in sorted({r["features"][j] for r in rows})[:-1]
            for v in (False, True)
        ]

    vocab = vocabulary(d)
    history = [
        nominate(vocabulary(block), block)
        for i in range(0, 512, 16)
        if (block := d[i : i + 16])
    ]
    inherited = [rec["rule"] for rec in history if rec["rule"]]
    fill = Random(919300 + h).sample(vocab, len(vocab))
    order = Random(919400 + h).sample(inherited, len(inherited))
    trials = {}
    for k, prior in [
        ("empty", []),
        ("full", order),
        ("recent", [r["rule"] for r in history[-16:][::-1] if r["rule"]]),
        ("exhaustive", vocab),
    ]:
        shortlist = list(dict.fromkeys(prior + fill))[
            : len(vocab) if k == "exhaustive" else 16
        ]
        r = nominate(shortlist, d)
        gain = 0
        if r["rule"]:
            j, cut, v = r["rule"]
            gain = sum(delta(row) for row in q if (row["features"][j] > cut) == v)
        trials[k] = dict(
            r,
            net=gain,
            granted=gain > 0,
            offered=shortlist if k != "exhaustive" else None,
        )
    return dict(history=history, trials=trials)


def train(h):
    data = load(out / f"teach{h}.gz")
    effects = list(map(delta, data["path"]["qualification"]["rows"]))
    net = sum(effects)
    lost = sum(x < 0 for x in effects)
    fits = {k: fit(p) for k, p in data.items()}
    print(
        h,
        net,
        lost,
        {k: sum(t["accepted"] for t in f["steps"]) for k, f in fits.items()},
        flush=True,
    )
    return dict(
        sha=sha256((out / f"teach{h}.gz").read_bytes()).hexdigest(),
        net=net,
        lost=lost,
        strict=net > 0 and not lost,
        bounded=net > 0 and lost <= 5,
        fits=fits,
        priority=priority(data["path"], h),
    )


if __name__ == "__main__":
    scratch.mkdir(exist_ok=True, parents=True)
    src = cycle.exe.parent.parent.parent / "nominate/src/lib.rs"
    assert (
        sha256(src.read_bytes()).hexdigest()
        == "824b451cfaa7c8fe62428af56338e58548f83bfd779570bff73709cb3f6c3ca9"
    )
    lib = scratch / "liblearn_qualification.rlib"
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "--crate-type=lib",
            "--crate-name",
            "learn_qualification",
            src,
            "-o",
            lib,
        ],
        check=True,
    )
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "--extern",
            f"learn_qualification={lib}",
            "foundation/coexist/nominate.rs",
            "-o",
            scratch / "nominate",
        ],
        check=True,
    )
    write(
        out / "frozen.json", dict(parents=parents, models=[train(h) for h in range(3)])
    )

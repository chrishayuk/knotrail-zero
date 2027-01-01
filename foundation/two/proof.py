"""Export minimal reply-tree receipts and isolate any win outside both source sets."""

import shutil, tempfile, json, subprocess
from assess import act, cycle, alternatives
from world import lab, replay, advance, outcome, moves, load, write
from pathlib import Path


def trace(g, root, model, detail=False):
    choices = []
    rows = []

    def visit(b, path, us):
        opts = moves(g, b)
        if not opts:
            return outcome(g, b) == (1 if us else -1)
        if us:
            m = act(g, b, path, model)
            choices.append(m)
            if detail:
                offers, x = alternatives(g, b, path)
                rows.append(
                    dict(
                        suffix=list(path[len(root) :]),
                        offers=offers,
                        observations=x,
                        chosen=m,
                    )
                )
            return visit(advance(g, b, m), path + (m,), False)
        return all(visit(advance(g, b, a), path + (a,), True) for a in opts)

    return visit(replay(g, root), root, True), bytes(choices).hex(), rows


def check(g, lab):
    report = load(lab / f"{g}-assessment.json")
    roots = load(lab / f"{g}-boards.json")["ends"]
    streams = load(lab / f"{g}-proofs.gz")
    exe = Path("work/f2") / f"verify-{g}"
    exe.parent.mkdir(exist_ok=True, parents=True)
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            *(["--cfg", "disc"] if g == "o" else []),
            "foundation/two/verify.rs",
            "-o",
            exe,
        ],
        check=True,
    )
    expected = {"original": report["original"], "alternative": report["alternative"]}
    for tag in ("", "-net"):
        for j in range(3):
            name = f"{g}{j}{tag}"
            last = "original"
            for k, r in enumerate(report[name]):
                if r["accepted"]:
                    last = f"{name}/{k}"
                    expected[last] = r["wins"]
                assert r["wins"] == expected[last]
    assert set(streams) == set(expected)
    for name, seq in streams.items():
        data = "".join(
            f"{bytes(root).hex()} {actions}\n"
            for root, actions in zip(roots, seq, strict=True)
        )
        results = subprocess.check_output([exe], input=data, text=True).splitlines()
        assert len(results) == 128
        assert [j for j, x in enumerate(results) if int(x)] == expected[name]
    print(g, len(expected) * 128, "independent tree verdicts", flush=True)


def emit(g):
    report = load(lab / f"{g}-assessment.json")
    roots = [tuple(r) for r in load(lab / f"{g}-boards.json")["ends"]]
    models = {"original": {"entries": []}, "alternative": None}
    for tag in ("", "-net"):
        for j in range(3):
            name = f"{g}{j}{tag}"
            fit = load(lab / (name + ".json"))
            for k, r in enumerate(report[name]):
                if r["accepted"]:
                    models[f"{name}/{k}"] = fit["models"][k + 1]
    write(
        lab / f"{g}-proofs.gz",
        {
            key: [trace(g, root, model)[1] for root in roots]
            for key, model in models.items()
        },
    )
    check(g, lab)


def intervention():
    name = "o0-net"
    result = load(lab / "o-assessment.json")
    step = 8
    before = set(result[name][step - 1]["wins"])
    after = set(result[name][step]["wins"])
    new = after - before
    assert not new.intersection(result["alternative"] + result["original"])
    trial = load(lab / (name + ".json"))
    full = trial["models"][-1]
    # Exercise independent withdrawal and restoration on a copy, never on the training head.
    with tempfile.TemporaryDirectory(dir=lab) as d:
        folder = Path(d) / "counterfactual"
        shutil.copytree(lab / name, folder)
        db = folder / "state"
        assert cycle.run(db, "export", "o") == full
        cycle.run(db, "change", step, "true", "false")
        masked = cycle.run(db, "export", "o")
        cycle.run(db, "change", step, "true", "true")
        restored = cycle.run(db, "export", "o")
        assert restored == full
    roots = [tuple(r) for r in load(lab / "o-boards.json")["ends"]]
    variants = {
        "base": {"entries": []},
        "fit0": None,
        "prior": trial["models"][step],
        "revised": full,
        "withdrawn": masked,
        "restored": restored,
    }
    sample = {}
    for j in sorted(before ^ after):
        decisions = {}
        for label, model in variants.items():
            won, _, rows = trace("o", roots[j], model, True)
            decisions[label] = {"won": won, "decisions": rows}
        assert decisions["prior"] == decisions["withdrawn"]
        assert decisions["revised"] == decisions["restored"]
        assert decisions["prior"]["won"] != decisions["revised"]["won"]
        sample[j] = dict(path=roots[j], decisions=decisions)
        print("witness", j, {k: v["won"] for k, v in decisions.items()}, flush=True)
    write(
        lab / "intervention.json",
        dict(step=step, rule=full["entries"][step], cases=sample),
    )


if __name__ == "__main__":
    for g in "co":
        emit(g)
    intervention()

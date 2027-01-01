"""Structural installation, independent raw branch replay and internal qualification."""

from shared import *
from migrate import xrow, reference
from install import fallback, hashfile
import time

arms = ["guided", "same", "ten", "deep"]
envs = ["guided", "ten", "deep"]


def model(h, arm):
    return H / f"{arm}{h}.db"


def freeze(h, arm):
    cohort = read(O / f"fit{h}.gz")
    desc = cohort[arm]
    pool = read(H / f"pool{h}.gz")
    assert digest(pool) == cohort["pool"]
    groups = sorted({str(group(p[:6])) for p, _, _ in pool[: desc["n"]]})
    assert all(int(k) % 2 == 0 for k in groups)
    # Include the sample pool ancestry conservatively, even unused labels stay out.
    assert set(groups) <= set(cohort["origins"])
    rules = H / f"{arm}{h}.txt"
    assert desc["trees"] == hashfile(rules)
    recipe = (
        [
            T / f
            for f in [
                "distil.py",
                "mask.cpp",
                "guide.rs",
                "make.py",
                "queries.h",
                "students.py",
            ]
        ]
        + [B / p for p in ("teach.cpp", "bits.h", "direct.h", "train.cpp", "play.cpp")]
        + [
            E / p
            for p in (
                "runtime.py",
                "src/main.rs",
                "src/old.rs",
                "build.py",
                "links.h",
                "pair.cpp",
            )
        ]
        + [
            Path("championship2/src/lib.rs"),
            Path("src/mcts.rs"),
            Path("results/championship/guided.model"),
            Path("results/championship2/compact.bin"),
            Path("results/championship2/filter.rules"),
        ]
    )
    manifest = dict(
        recipe={str(p): hashfile(p) for p in recipe},
        generation=(V / "pin").read_text(),
        seed=h + 1001500,
        arm=arm,
        **desc,
        groups=groups,
    )
    inputs = groups + [manifest["generation"], digest(manifest), desc["labels"]]
    data = dict(
        tables=fallback(),
        plan=plan(0, "old"),
        models={"old": rules.read_text()},
        manifest=digest(manifest),
        sources=inputs,
        checks=[],
    )
    db = model(h, arm)
    if not db.exists():
        pending = db.with_suffix(".pending")
        assert not pending.exists()
        pin = subprocess.check_output(
            [BIN, "install", pending], input=json.dumps(data), text=True
        ).strip()
        pending.replace(db)
        db.with_suffix(".pin").write_text(pin)
    pin = db.with_suffix(".pin").read_text()
    with player(db, pin) as (act, base1, exp):
        assert (
            exp["models"] == data["models"]
            and exp["plan"] == data["plan"]
            and exp["manifest"] == digest(manifest)
        )
        xs = [xrow(p, i, 3) for p, _, options in pool[:6] for i in options]
        steps = call("walk", db, pin, [dict(name="old", x=x) for x in xs])
        assert all(
            reference(rules.read_text(), x) == row["values"]
            and len(row["values"]) == 220
            for x, row in zip(xs, steps, strict=True)
        )
        result = games(read(R / "dev.gz"), act, base1)
        return dict(
            manifest=manifest,
            pin=pin,
            bytes=db.stat().st_size,
            counts=exp["counts"],
            probes=len(xs),
            dev=result,
        )


def designation():
    dev = [read(O / f"graphs{i}.gz") for i in range(6)]
    stats = {k: [mean(points(row[k]["dev"])) for row in dev] for k in arms}
    return dict(
        dev=stats,
        arm=max(envs, key=lambda k: mean(stats[k])),
        pins=[{a: r[a]["pin"] for a in arms} for r in dev],
    )


def open_student(h, arm):
    return player(model(h, arm), read(O / f"graphs{h}.gz")[arm]["pin"])


def play(which, roots, arm):
    from contextlib import nullcontext

    if which == "external":
        from examine import rival

        ctx = rival()
    else:
        ctx = nullcontext(None)
    data = []
    with ctx as opponent, player(V / "museum", (V / "pin").read_text()) as (
        old,
        base1,
        _,
    ):
        against = (
            base1
            if opponent is None
            else lambda p, s: max(moves(s), key=opponent(p).__getitem__)
        )
        prior = games(roots, old, against)
        for h in range(6):
            with open_student(h, arm) as (act, _, _):
                row = {"new": games(roots, act, against)}
                if opponent is None:
                    row["versus"] = games(roots, act, old)
                data.append(row)
    write(O / (which + ".gz"), dict(roots=roots, arm=arm, games=data, old=prior))
    stats = {k: [mean(points(r[k])) for r in data] for k in row}
    print(which, stats, "reference", mean(points(prior)), flush=True)
    return min(stats["new"][0], mean(stats["new"])) > 50 and (
        mean(stats["versus"]) > 50
        if opponent is None
        else mean(stats["new"]) > mean(points(prior))
    )


def run():
    for h in range(6):
        target = O / f"graphs{h}.gz"
        if target.exists() and all(model(h, k).exists() for k in arms):
            continue
        for _ in range(300):
            check()
            if (H / f"pool{h}.gz").exists():
                break
            time.sleep(2)
        assert (H / f"pool{h}.gz").exists()
        pack = {k: freeze(h, k) for k in arms}
        write(target, pack)
        print("installed", h, flush=True)
    selection = designation()
    write(O / "selection.json", selection)
    arm = selection["arm"]
    print("frozen", arm, {k: mean(z) for k, z in selection["dev"].items()}, flush=True)
    prior = read(O / "teacher.gz")["roots"]
    roots = fresh(128, 1001700, prior)
    if play("hold", roots, arm):
        play("external", fresh(256, 1001701, prior + roots), arm)
    else:
        print("internal gate failed", flush=True)


if __name__ == "__main__":
    run()

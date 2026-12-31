from generate import load, write, out, run, digest
from permission_scores import summary, final, frontier, caps, pin


def assess(rows):
    dev = load(out / "choices.json")
    q = load(out / "qualification.json")
    assert q["scope"]["development"] == digest(dev) and q["scope"]["source"] == pin
    strategies = {
        k: [[i, c] for i in final]
        for k, c in zip(["reject", "once", "three", "repeat"], [0, 1, 3, "repeat"])
    }
    strategies.update(load(out / "frontier.json")["plans"])
    strategies.update(
        stop=dev["terminal_stop"],
        nominee=dev["nominees"],
        screen=[h["deployed"] for h in q["histories"]],
    )
    return dict(
        observations=digest(rows),
        strategies={k: summary(rows, v) for k, v in strategies.items()},
        oracle=frontier(rows),
    )


if __name__ == "__main__":
    assert load(out / "qualification.json")["scope"]["private"] == digest(
        load(out / "panel1.gz")
    )
    for k in (2, 3):
        run(k)
    a, b = [load(out / f"panel{k}.gz") for k in (2, 3)]
    parts = [assess(v) for v in (a, b, a + b)]
    stable = [
        [i, c, x, y]
        for i, (xs, ys) in enumerate(zip(*(p["oracle"]["scores"] for p in parts[:2])))
        for c, x, y in zip(caps, xs, ys)
        if min(x, y) > 50
    ]
    write(out / "assessment.json", dict(parts=parts, positive_both=stable))
    print("screen", [p["strategies"]["screen"]["score"] for p in parts])

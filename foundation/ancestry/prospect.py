"""Keep qualification data separate from both producer data and examination."""

from origins import g, out, fetch, training, screening, generate, depths
from acquisition import freeze
from authority import decide
from statistics import mean


def chain(model, depth, arm):
    return [model["nodes"][j] for j in model["paths"][str(depth)][arm]]


def games(panel):
    return [s for _, pairs in panel for pair in pairs for s in pair]


def score(s, path):
    accepted = decide(s, path)
    forced = (1 + decide(s[1:], path[1:])) if len(s) > 1 else 0
    return ((s[forced][1] - s[0][1]) / 2, (s[accepted][1] - s[0][1]) / 2)


def gain(panel, path):
    return [100 * mean(col) for col in zip(*(score(s, path) for s in games(panel)))]


def qualification():
    decisions = []
    for h in range(6):
        model = fetch(f"model{h}")
        cases = fetch(f"q{h}")
        rec = {}
        for d in depths:
            path = chain(model, d, "prospective")
            assert {r for r, _ in cases}.isdisjoint(path[0]["closure"])
            force, whole = gain(cases, path)
            rec[str(d)] = dict(
                before=[force, whole], accepted=whole > 0, pin=path[0]["scope"]
            )
        decisions.append(dict(screen=g.digest(cases), records=rec))
    return dict(freeze=g.load(out / "freeze.json"), histories=decisions)


if __name__ == "__main__":
    assert freeze() == g.load(out / "freeze.json")
    generate(screening(), training())
    q = qualification()
    g.write(out / "qualified.json", q)
    print(
        "admitted",
        [sum(h["records"][str(d)]["accepted"] for h in q["histories"]) for d in depths],
    )

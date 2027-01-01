"""Private discovery. All competitive candidates use the same routing implementation."""

import sys

sys.path.insert(0, "foundation/direct")
from lab4 import *
from runtime import *


def plan(h, name):
    ensemble = name.startswith("ensemble")
    arms = [h, h + 3] if ensemble else [h]
    tag = name.split("-")[-1]
    root = {
        "a": ("a", 220),
        "b": ("b", 220),
        "plain": ("c", 220),
        "small": ("r", 220),
        "large": ("r", 880),
    }.get(tag, ("r", 440))
    return {
        "members": (
            []
            if name == "old"
            else [root[0] + str(j) + "_" + str(root[1]) for j in arms]
        ),
        "pairs": (
            ["p" + str(j) + "_160" for j in arms] if tag in ["pair", "strict"] else []
        ),
        "switch": 4000 if tag == "strict" else 0,
        "from": 8,
        "to": 19,
        "fallback": 5000,
        "blend": int(tag == "blend"),
    }


def prior(h):
    return "".join(
        a["definition"]["program"] for a in read(R / f"fit{h}.gz")["records"][1:-1]
    )


def lab(h, names):
    plans = {k: plan(h, k) for k in names}
    models = {"old": Forest(prior(h))}
    for k in plans.values():
        for key in k["members"] + k["pairs"]:
            if key not in models:
                tag, n = key.split("_")
                models[key] = Forest(textof(V / tag, int(n)))
    return models, plans


def offer(h):
    f = Forest(textof(V / f"r{h}", 440))
    lines = (V / f"t{h}").read_text().splitlines()
    assert len(lines) == 24576
    seen = set()
    with open(V / f"q{h}", "w") as out:
        for i, s in enumerate(lines):
            line, *values = s.split()
            assert (
                8 <= len(line) <= 19
                and group(line[:6]) % 4 == 2 * int(i >= 16384)
                and group(line) not in seen
            )
            seen.add(group(line))
            if i < 16384:
                continue
            z = f.scores(line)
            x, y = best(z)
            lead = z[x] - z[y]
            if lead < 800000:
                assert values[x] != "-3000" and values[y] != "-3000"
                print(line, x, y, lead, x, values[x], y, values[y], file=out)
    n = len((V / f"q{h}").read_text().splitlines())
    with open(V / f"q{h}") as f, open(V / f"p{h}", "w") as out, open(
        V / f"p{h}.log", "w"
    ) as log:
        subprocess.run(
            [V / "grow", str(n), "5", "160", "4", str(401 + h), "1"],
            stdin=f,
            stdout=out,
            stderr=log,
            check=True,
        )


def develop(h, names, tag):
    models, plans = lab(h, names)
    roots = read(R / "dev.gz")
    data = {}
    for name, p in plans.items():
        data[name] = games(roots, route(models, p, lambda line, s: base(s)))
        print(h, name, mean(points(data[name])), flush=True)
    save(Z2 / f"{tag}{h}.gz", data)


if __name__ == "__main__":
    import time

    for h in range(6):
        for i in range(300):
            if (V / f"c{h}").exists():
                break
            time.sleep(2)
        assert not (V / "STOP").exists()
        offer(h)
        develop(
            h,
            [
                "old",
                "a",
                "b",
                "plain",
                "small",
                "middle",
                "large",
                "blend",
                "pair",
                "strict",
            ],
            "dev",
        )
    for h in range(3):
        develop(
            h,
            ["ensemble-" + s for s in ["middle", "large", "blend", "pair", "strict"]],
            "duo",
        )

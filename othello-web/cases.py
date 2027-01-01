"""Two offline interventions, with complete legal boards embedded."""

from pathlib import Path
from panel import start, apply, options
import json

v = Path(__file__).resolve().parent / "v1"


def load(k):
    return json.loads((v / "data" / f"{k}.json").read_text())


def replay(h):
    b = start()
    for i, m in enumerate(bytes.fromhex(h)):
        apply(b, "BW"[i % 2], m)
    return b


def lines():
    d = load("game6077")
    path = d["case"]["prefix"]
    paths = []
    for continuation, margin in [([48, 49, 56, 57], -2), ([48, 49, 57, 64, 56], 14)]:
        b = replay(path)
        assert len(path) // 2 % 2 == 1
        steps = ["".join(b)]
        for i, m in enumerate(continuation):
            c = "WB"[i % 2]
            if i == 1:
                assert options(b, c) == [49]
            apply(b, c, m)
            steps.append("".join(b))
        assert (
            b.count("W") - b.count("B") == margin
            and not options(b, "B")
            and not options(b, "W")
        )
        paths.append(dict(states=steps, moves=continuation))
    return dict(
        paths=paths,
        terms=[
            r
            for r in d["terms"]
            if r["history"] == "1"
            and r["source"] == "base"
            and r["index"] in ("22", "23")
        ],
        scores=[r for r in d["scores"] if r["history"] == "1" and r["stage"] == "1"],
    )


def address():
    d = load("address")
    for collection in d.values():
        for r in collection.values():
            b = replay(r["path"])
            c = "BW"[len(r["path"]) // 2 % 2]
            assert "".join(r["board"]) == "".join(
                "." if q == "." else "X" if q == c else "O" for q in b
            )
            assert list(r["wdl"]) == [
                "ABCDEFGH"[m % 8] + str(1 + m // 8) for m in options(b, c)
            ]
    return d


def persistence():
    d = load("persistence")
    trace = d["trace"]
    assert replay(trace["snapshot"]) == [
        ".BW"[x] if x >= 0 else "W" for row in trace["board"] for x in row
    ]
    r = d["counterexample"]
    states = [
        "".join(replay(r["snapshot"] + r["line"][:t]))
        for t in range(0, len(r["line"]) + 1, 2)
    ]
    assert r["square"] == 54 and 54 in r["blind"] and 54 not in r["second"]
    assert all(b[54] != states[-1][54] for b in states[:-1])
    return dict(trace=trace, states=states)


def make():
    head = Path(__file__).with_name("case.in").read_text().split("<script>")[0]
    body = Path(__file__).with_name("persistence.in").read_text()
    (v / "exhibits/persistence.html").write_text(
        head.replace("@@NAME@@", "What stays put?")
        + body.replace("@@DATA@@", json.dumps(persistence(), separators=(",", ":")))
    )
    for k, values in [("address", address()), ("game6077", lines())]:
        (v / "exhibits" / f"{k}.html").write_text(
            Path(__file__)
            .with_name("case.in")
            .read_text()
            .replace("@@DATA@@", json.dumps(values, separators=(",", ":")))
            .replace(
                "@@NAME@@", "Game 6077" if k == "game6077" else "One changed address"
            )
        )


if __name__ == "__main__":
    make()

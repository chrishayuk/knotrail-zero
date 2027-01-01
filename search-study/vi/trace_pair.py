"""Reconstruct the post-hoc two-byte lesson with an independent policy scorer."""

from inspect_case import observe, proof, evaluate, source, closure, move
from measure import p, load
from score import replay
import json
import sys


def example():
    d = load("confirm/proof-0.gz")
    r = load("confirm/end.json.gz")[404]
    b, c = replay(r[0])
    b = "".join(b)
    assert c == "B"
    data = {}
    edits = load("single/edits.json.gz")[0]
    for name, m, i in [
        ("initial", "A", 0),
        ("cut", "A", 1),
        ("guided", "K1", 1),
        ("muted", "K1", 1),
    ]:
        run = load("confirm/h0-" + m + ".gz")[i]
        terms = run["terms"]
        if name == "muted":
            terms = [t if t[1:3] != [3, 16] else t[:5] + [0] for t in terms]
        scores = evaluate(b, c, 1, terms)
        pick = max(scores, key=lambda a: scores[a][0])
        tree = proof(b, c, c, 1, terms)
        if name != "muted":
            j = d["names"].index(f"{m}.{i}")
            assert [pick, tree["v"]] == d["rows"][404][1][2 * j : 2 * j + 2]
        data[name] = dict(
            choice=pick, scores=scores, terms=terms, tree=tree, exact=move(b, c, pick)
        )
    assert [s["choice"] for s in data.values()] == [56, 56, 7, 56]
    assert [s["tree"]["v"] for s in data.values()] == [-1, -1, 1, -1]
    base = observe(b, c, 1)
    assert base[7][1][3] == base[7][1][16] == 80
    assert data["guided"]["scores"][7][0] - data["muted"]["scores"][7][0] == 187366
    assert [t[0] for t in data["guided"]["terms"] if t[1:3] == [3, 16]] == [1206, 1212]
    cells = [0 if t == "." else 1 if t == c else 2 for t in b]
    marked = closure(cells, source(1)[1])
    assert marked[5] == 3 and cells[6] == 2
    assert (
        edits["1"]["learned"] == 2
        and edits["1"]["live"] == load("confirm/h0-K1.gz")[1]["pin"]
    )
    return dict(board=b, paths=data, edits=edits, ledger=r[0])


if __name__ == "__main__":
    d = example()
    code = (
        (p / "pair.in")
        .read_text()
        .replace("__PAYLOAD__", json.dumps(d, separators=(",", ":")))
    )
    if "build" in sys.argv:
        (p / "pair.html").write_text(code)
    assert (p / "pair.html").read_text() == code
    print(
        [
            (m, t["choice"], t["tree"]["swing"], t["tree"]["ends"])
            for m, t in d["paths"].items()
        ]
    )

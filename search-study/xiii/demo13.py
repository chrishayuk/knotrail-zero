"""Build the standalone inspector from the actual panel records."""

from pathlib import Path
import gzip, json, random

here = Path(__file__).resolve().parent


def load(file):
    return json.loads(gzip.decompress((here / "results" / file).read_bytes()))


def panel(g, i):
    data = load(f"{g}-{i}-out.gz")["challenge"]
    inp = load(f"{g}-{i}-input.gz")["challenge"]
    scores = [t[2][7] for t in data["trace"]]
    order = list(range(len(scores)))
    random.Random(175000003 if i == 2 else 171000 + 100 * ord(g) + i).shuffle(order)
    order.sort(key=lambda j: -scores[j])
    if i != 2:
        assert order == load(f"{g}-{i}-analysis.gz")["rank"]["expanded"]["order"]
    rows = []
    for j in order:
        a, b, path = inp[j]
        s = "".join(
            "1" if a >> k & 1 else "2" if b >> k & 1 else "0" for k in range(64)
        )
        _, x, y, *_ = data["proof"][j]

        def cell(m):
            return next(k for k in range(m, 48, 8) if s[k] == "0") if g == "c" else m

        rows.append([j, round(scores[j], 12), x[1], y[1], cell(x[0]), cell(y[0]), s])
    assert sum(s > 0 for _, s, *_ in rows) == sum(s > 0 for s in scores)
    return rows


data = {g + str(i): panel(g, i) for g in "co" for i in range(3 if g == "c" else 2)}
(here / "Judgement.html").write_text(
    (here / "Judgement.template")
    .read_text()
    .replace("@@DATA@@", json.dumps(data, separators=(",", ":")))
)

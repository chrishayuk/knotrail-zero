"""Count eligible mirror classes exhaustively without selecting any confirmation seed."""

from report import home, prior, get, key
from itertools import product
import gzip, json


def capacity():
    root = home.parents[1]
    past = set()

    def register(lines):
        past.update(key(s) for s in lines if len(s) == 6)

    register(
        [
            "".join(str(int(c) - 1) for c in s)
            for s in (root / "results/championship/openings.txt")
            .read_text()
            .splitlines()[1:]
        ]
    )
    for tag in ["championship2", "clock-cup"]:
        register((root / "results" / tag / "openings.txt").read_text().splitlines())
    with gzip.open(home.parent / "native-clock/records.gz", "rt") as f:
        register(json.loads(next(f))["roots"].splitlines())
    z = home.parent / "rc2/results"
    for i in range(6):
        register(
            [list(bytes.fromhex(p)) for p in prior("c-train" + str(i), z)["private"]]
        )
    for i in range(2):
        register([list(bytes.fromhex(p)) for p in prior("c-test" + str(i), z)])
    d = home.parent / "direct/results"
    register(prior("dev", d))
    for tag in ("hold", "native", "scale"):
        register(prior(tag, d)["roots"])
    for tag in ("hold", "screen"):
        register(prior(tag)["roots"])
    universe = {key(s) for s in product(range(7), repeat=6)}
    allowed = {v for v in universe if v % 2}
    print(
        "Origin groups, eligible, previously unused",
        len(universe),
        len(allowed),
        len(allowed - past),
    )
    for tag in ("teacher", "hold", "external"):
        if not (home / "results" / (tag + ".gz")).exists():
            break
        lines = get(tag)["roots"]
        assert len({key(s) for s in lines} & (allowed - past)) == len(lines)
        register(lines)
        print(tag, "unused after panel", len(allowed - past))


if __name__ == "__main__":
    capacity()

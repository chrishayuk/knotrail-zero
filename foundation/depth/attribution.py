"""Invoke the standalone binaries on held-out decision paths, outside the fitter."""

from lab import *
from report import blocks
import tempfile

assert __debug__


def verify(chain, pairs):
    expected = {}
    for p, m in pairs:
        assert m == expected.setdefault(p, m)
    with tempfile.TemporaryDirectory(dir=work) as folder:
        path = Path(folder) / "model"
        write_native(path, chain)
        response = subprocess.check_output(
            [work / f"{g}-player", path],
            input="".join(p + "\n" for p in expected),
            text=True,
        )
        assert list(map(int, response.split())) == list(expected.values())
        return len(expected)


def path_pairs(p, t, seat):
    return [(p + t[:j], int(t[j : j + 2], 16)) for j in range(2 * seat, len(t), 4)]


n = 0
for kind in ["home", "repeat", "six"] + (
    ["eight", "uct", "azg", "edax"] if disc else []
):
    aliases = read(out / f"{g}-{kind}.json")
    rows = [r for group in blocks(g, kind) for r in group]
    for h, players in enumerate(read(out / f"{g}-freeze.gz")["players"]):
        for name in ["6", "16", str(levels[-1])]:
            k = aliases[h][name]
            pairs = []
            for row in rows:
                p = row["root"]
                if kind in ("six", "eight"):
                    pairs.append((p, int(row["data"][k][0][:2], 16)))
                else:
                    for seat in [0, 1]:
                        pairs.extend(path_pairs(p, row["data"][seat][k][0], seat))
            n += verify(players[name], pairs)
    print(g, kind, n, flush=True)
if disc:
    from review import data

    rows = data("challenge")
    for h, players in enumerate(read(out / "t-freeze.gz")):
        for challenger in [True, False]:
            pairs = []
            for r in rows:
                for seat, (t, _) in enumerate(r["data"][h]["head"]):
                    pairs.extend(
                        path_pairs(r["root"], t, seat if challenger else 1 - seat)
                    )
            n += verify(players["inherit"][: 7 if challenger else 3], pairs)
    print(g, "fresh", n, flush=True)
save(out / f"{g}-attribution.json", dict(checks=n))

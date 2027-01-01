"""Offline audit using frozen proposal streams. Standard Python and rustc."""

import sys
import subprocess
import tempfile
import json
from pathlib import Path
from tables import read
from local_view import propose

folder = Path(__file__).resolve().parent
sys.path.append(str(folder.parent / "repair"))
from verify import fires, tree, build, digest  # noqa: E402


def models(g):
    fits = read(g + "-fits.gz")
    lessons = read(g + "-lessons.gz")
    assert {k: digest(v) for k, v in fits.items()} == json.loads(
        (folder / "results" / (g + "-seal.json")).read_text()
    )
    ids = set()
    for k, rows in lessons.items():
        fit = fits[k]
        assert len(rows) == 768
        assert not ids.intersection(r["id"] for r in rows)
        ids.update(r["id"] for r in rows)
        role = k[1:] or "release"
        data = {}
        for split, group in [("discovery", rows[:512]), ("qualification", rows[512:])]:
            data[split] = dict(
                game=fit["model"]["game"],
                source=f"retain/{g}/{k[0]}/{role}/{split}@{digest(group)}",
                rows=group,
            )
        assert digest(data) == fit["source"]
        steps = fit["steps"]
        assert len(fit["pins"]) == 1 + len(steps)
        for i, (step, rule) in enumerate(
            zip(steps, fit["model"]["entries"], strict=True)
        ):
            assert (
                step["base"] == fit["pins"][i]
                and step["revision"] == fit["pins"][i + 1]
            )
            q = step["qualification"]
            assert (
                step["accepted"]
                == rule["accepted"]
                == (q["improved"] + q["degraded"] >= 8 and q["net"] > 0)
            )
    assert len(ids) == len(fits) * 768
    return fits, ids


def connect():
    fits, ids = models("c")
    for r in read("c-test.gz") + read("middle.gz"):
        b = (0, 0)
        path = [int(c) - 1 for c in r["path"]]
        assert bytes(path).hex() not in ids
        for col in path:
            height = ((b[0] | b[1]) >> (7 * col) & 63).bit_count()
            assert height < 6
            b = b[1], b[0] | 1 << (7 * col + height)
        assert set(r["legal"]) == set(map(int, r["wdl"]))
        assert set(r["source"]) <= set(r["legal"])
        for h in range(6):
            pair = propose(
                b,
                r["source"],
                r["legal"],
                fits[str(h) + "rank"]["model"],
                fits[str(h) + "permit"]["model"],
                fires,
            )
            assert list(pair) == r["players"][h] and pair[0] not in r["source"]
    print("2049 Connect Four rows reconstructed, WDL from recorded Pons vectors")


def matches(exe):
    rows = read("ladder.gz")
    assert len(rows) == 512 and len({r["pin"] for r in rows}) == 1
    seen = set()
    roots = {}
    records = []
    checks = read("charge.gz")
    idx = iter(read("impact.gz"))
    for r in rows:
        i = r["i"]
        ident = (i, r["role"], r["rival"], r["us"])
        assert ident not in seen
        seen.add(ident)
        assert roots.setdefault(i, r["root"]) == r["root"]
        assert len(r["pair"]) == 2
        for seat, (line, v, log) in enumerate(r["pair"]):
            path = bytes.fromhex(line)
            assert path.startswith(bytes(r["root"])) and len(path) == len(
                r["root"]
            ) + len(log)
            records.append((line, v * (-1) ** seat))
            occupied = 4 + len(r["root"])
            stop = i < 32 and ident[1:] == ("retain", "base", 5000)
            if stop:
                tests = iter(checks[i][seat])
            prev = 2
            for ply, (n, t, k, lines, cost) in enumerate(log, len(r["root"])):
                if path[ply] == 64:
                    assert not n and not t and not lines
                    continue
                me = ply % 2 == seat
                mode = r["role"] if me else r["rival"]
                if mode in ("azg", "edax1"):
                    assert n is None and not lines
                else:
                    assert n >= 2 and t > 0 and 0 <= cost <= t
                    assert bool(lines) == (
                        mode in ("renew", "retain") and occupied >= 56
                    )
                    assert (k in (0, 1)) == (occupied >= 56)
                if lines and stop:
                    p, a, b, x, timing = next(tests)
                    assert (p, a, b) == (ply, prev, k) and x[2:4] == [path[ply], n]
                    assert bool(timing) == (prev == 2)
                    if timing:
                        assert timing["full"][:2] == timing["retain"][:2] == x[:2]
                    effect = next(idx)
                    assert effect[:6] == [i, seat, ply, k, x[0], path[ply]]
                    for policy, prior, m in effect[-1].values():
                        assert prior == x[int(policy != k)]
                        if prior == x[0]:
                            assert m == path[ply]
                    prev = k
                occupied += 1
            if stop:
                assert next(tests, None) is None
    assert next(idx, None) is None and len({tuple(v) for v in roots.values()}) == 64
    out = subprocess.check_output(
        [exe], input="".join(f"o {s}\n" for s, v in records), text=True
    )
    assert list(map(int, out.split())) == [v for s, v in records]
    print(len(records), "Guided games verified including both seats and forced passes")


def verify():
    connect()
    fits, ids = models("o")
    assert len(fits) == 6
    count = 0
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        build(root / "proof", "two/verify.rs", ["--cfg", "disc"])
        for j in range(2):
            d = read(f"o{j}.gz")
            assert len(d["paths"]) == 512
            for p in d["paths"]:
                k = bytes(p).hex()
                assert k not in ids
                ids.add(k)
            proofs = d["proofs"] | read(f"ablate{j}.gz")["proofs"]
            assert len(proofs) == 32
            for seq in proofs.values():
                tree(root / "proof", d["paths"], seq)
                count += len(seq)
        print(count, "independent Othello guarantee checks")
        build(root / "audit", "cup/audit.rs")
        matches(root / "audit")


if __name__ == "__main__":
    verify()

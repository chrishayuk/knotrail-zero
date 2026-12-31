"""Check all recorded paths, pins, scopes and statistics. Optional native live cross-check."""

from generate import out, models, digest, load, write
from permission_scores import pin, at, stop, frontier, caps
from select_fit import nominate, screen
from foundation.permissions.assess import assess
from foundation.permissions.replicate import replicate
from seeds import scores, new_programs
from world import key, replay, advance, outcome, moves
from base import candidate
import subprocess
import tempfile
import sys
from pathlib import Path


def audit(rows, limited=False):
    ledger = {}
    count = 0
    for root, *groups in rows:
        for group in groups:
            for pair in group:
                assert len(pair) == 2
                for seat, s in enumerate(pair):
                    repeated = s[-1][0]
                    last = -1
                    assert len(s[-1]) == 2 and len(s) <= (3 if limited else 26)
                    assert s[0][:2] == group[0][seat][0][:2]
                    for fork in s:
                        path, score, *metadata = fork
                        assert path.startswith(root) and score in [-1, 0, 1]
                        black = score * (-1) ** seat
                        assert ledger.setdefault(path, black) == black
                        count += 1
                        if metadata:
                            ply, n, _, _, _, a, b = metadata
                            assert last < ply and ply % 2 == seat and 16 <= n <= 40
                            last = ply
                            assert path[: 2 * ply] == repeated[: 2 * ply]
                            assert (
                                a != b
                                and bytes.fromhex(path)[ply] == a
                                and bytes.fromhex(repeated)[ply] == b
                            )
    return count, ledger


def live(row, policy, entries, seat, vs=1, index=None):
    # Recompute the chosen path without access to any archived fork or future feature.
    from matches import choice, direct

    p = tuple(bytes.fromhex(row[0]))
    b = replay("o", p)
    i, r = policy
    used = 0
    allow = True
    while legal := moves("o", b):
        if len(legal) == 1:
            m = legal[0]
        elif len(p) % 2 != seat:
            m = direct("o", b, p, vs - 1)
        elif allow and 16 <= b.count(".") <= 40:
            (m, other), x = choice(b, p)
            if candidate({"entries": entries}, x):
                allow = not stop(r, used, [b.count("."), *x[:3]])
                if allow:
                    used += 1
                    m = other
        else:
            m = direct("o", b, p, 0)
        b = advance("o", b, m)
        p += (m,)
    seq = row[vs][i if index is None else index][seat]
    assert [bytes(p).hex(), outcome("o", b) * (-1) ** (len(p) + seat)] == seq[
        at(seq, r)
    ][:2]


def replay_all():
    f = load(out / "training.json")
    old, refs = models()
    new = new_programs()
    assert digest(old) == pin["programs"] and refs == pin["refs"]
    assert digest(new) == load(out / "new-pin.json")["programs"]
    seen = set()
    for h, rows in load(out / "new-lessons.gz").items():
        model = load(out / "new.gz")[h]
        assert len(rows) == 768 and len(model["pins"]) == len(model["steps"]) + 1
        panels = {}
        for row in rows:
            row.pop("seed")
            seen.add(key("o", replay("o", bytes.fromhex(row["id"]))))
        for k, group in [("discovery", rows[:512]), ("qualification", rows[512:])]:
            panels[k] = dict(
                game="Othello",
                rows=group,
                source=f"retain/o/{h}/solo/{k}@{digest(group)}",
            )
        assert digest(panels) == model["source"]
        for j, (r, e) in enumerate(
            zip(model["steps"], model["model"]["entries"], strict=True)
        ):
            assert model["pins"][j : j + 2] == [r["base"], r["revision"]]
            q = r["qualification"]
            assert (
                e["accepted"]
                == r["accepted"]
                == (q["net"] > 0 and q["improved"] + q["degraded"] >= 8)
            )
    assert len(seen) == 4608
    panels = [load(out / f"panel{i}.gz") for i in range(6)]
    seeds = [load(out / f"seed{i}.gz") for i in (7, 8)]
    assert [[row[0] for row in p] for p in panels] == load(out / "starts.json")
    ledger = {}
    count = 0
    for j, p in enumerate(panels + seeds):
        for root, *_ in p:
            k = key("o", replay("o", bytes.fromhex(root)))
            assert k not in seen
            seen.add(k)
        n, lines = audit(p, j in (4, 5))
        assert not ledger.keys() & lines.keys()
        ledger.update(lines)
        count += n
    with tempfile.TemporaryDirectory() as d:
        exe = Path(d) / "audit"
        subprocess.run(
            ["rustc", "--edition=2021", "-O", "foundation/cup/audit.rs", "-o", exe],
            check=True,
        )
        result = subprocess.check_output(
            [exe], input="".join("o " + s + "\n" for s in ledger), text=True
        )
        assert list(map(int, result.split())) == list(ledger.values())
    print(count, "references", len(ledger), "distinct terminal trajectories")
    dev, private, a, b, c, d = panels
    assert frontier(dev) == load(out / "frontier.json")
    choices = nominate(dev)
    assert choices == load(out / "choices.json")
    assert screen(choices, private) == load(out / "qualification.json")
    results = load(out / "assessment.json")
    assert [assess(v) for v in [a, b, a + b]] == results["parts"]
    stable = [
        [i, t, x, y]
        for i, (xs, ys) in enumerate(
            zip(*(p["oracle"]["scores"] for p in results["parts"][:2]))
        )
        for t, x, y in zip(caps, xs, ys)
        if min(x, y) > 50
    ]
    assert stable == results["positive_both"]
    tests = load(out / "replication.json")
    assert tests["observations"] == digest(c + d)
    for lbl, vs, m in [("A", 1, 512), ("B", 2, 128)]:
        assert [replicate(v, vs) for v in (c[:m], d[:m], c[:m] + d[:m])] == tests[lbl]
    assert f == [scores(v) for v in [*seeds, seeds[0] + seeds[1]]]
    return (
        dict(
            records=count, distinct=len(ledger), starts=len(seen) - 4608, lessons=4608
        ),
        [old, new],
        choices,
        panels,
        seeds,
    )


if __name__ == "__main__":
    report, (old, new), choices, panels, seeds = replay_all()
    write(out / "audit.json", report)
    if "--offline" not in sys.argv:
        checks = 0
        for seat in [0, 1]:
            for h, (i, r) in enumerate(choices["nominees"]):
                for p in panels[2:4]:
                    live(p[h], [i, r], old[i], seat)
                    checks += 1
            for p in panels[4:6]:
                for vs in [1, 2]:
                    for r in [1, "repeat"]:
                        live(p[0], [19, r], old[19], seat, vs, 0)
                        checks += 1
            for p in seeds:
                for i in range(1, 7):
                    live(p[i], [i, "repeat"], new[i], seat)
                    checks += 1
        print("live games", checks)
        write(out / "live.json", dict(games=checks))

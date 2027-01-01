"""Construct the research-only Core/Learn recipe and recover from a cold read."""

from private import *
from consumer import call
import hashlib


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def program():
    return {
        f: sha(B / f)
        for f in [
            "direct.h",
            "bits.h",
            "play.cpp",
            "teach.cpp",
            "train.cpp",
            "private.py",
            "lab4.py",
        ]
    }


def manifest(h):
    scope = f"legal-direct/rehearsal/{h}"
    spec = (U / f"d{h}").read_text()
    evidence = U / f"deep{h}.txt"
    roots = [s.split()[0] for s in evidence.read_text().splitlines()]
    assert len(roots) == 16384 and len(set(map(group, roots))) == 16384
    assert all(len(s) < 6 or not group(s[:6]) % 2 for s in roots)
    keys = sorted({str(group(s[:6])) for s in roots})
    bank = [
        item(
            dict(teacher=[16384, 10, 981310 + h], source=program(), tape=sha(evidence)),
            scope + "/evidence",
            origins=keys,
            promote=True,
            execute=False,
        )
    ]
    lines = spec.splitlines(keepends=True)
    for i in range(0, len(lines), 20):
        fit = item(
            dict(program="".join(lines[i : i + 20]), fit=[16384, 3, 220, 6, 1 + h, 0]),
            scope + f"/rules/{i}",
            parents=[0],
            execute=True,
        )
        fit["promoted"] = [0]
        bank.append(fit)
    screen = [read(R / f"practice{i}.gz") for i in range(6)]
    scores = {a: mean(mean(points(z[a])) for z in screen) for a in screen[0]}
    choice = max(scores, key=scores.get)
    guard, threshold = map(int, choice.split("-"))
    checks = read(R / "dev.gz")
    selection = item(
        dict(
            guard=guard,
            threshold=threshold,
            practice=digest(screen),
            scores={a: str(v) for a, v in scores.items()},
            references=[sha(U / f"d{j}") for j in range(6)],
        ),
        scope,
        checks=sorted(str(group(p)) for p in checks),
        parents=list(range(1, len(bank))),
        execute=True,
    )
    selection["reason"] = (
        "shared private choice across six fits, unknown prior origins, lab only"
    )
    bank.append(selection)
    return bank


def open_player(db, h):
    rows = db["rows"]
    scope = f"legal-direct/rehearsal/{h}"
    cfg = use(rows[-1], scope)
    spec = "".join(
        use(row, scope + f"/rules/{20*i}")["program"]
        for i, row in enumerate(rows[1:-1])
    )
    assert hashlib.sha256(spec.encode()).hexdigest() == cfg["references"][h]
    assert rows[0]["definition"]["source"] == program()
    return route([Model, Guarded][cfg["guard"]](spec), cfg["threshold"])


def frozen(h):
    data = read(R / f"fit{h}.gz")
    db = reopen_view(data["records"])
    assert db["pin"] == data["pin"]
    return open_player(db, h)


def freeze(h):
    bank = manifest(h)
    with tempfile.TemporaryDirectory(dir=U) as d:
        path = Path(d) / "db"
        view = reopen(path, bank)
        assert (
            use(view["rows"][0], bank[0]["scope"], "promote") == bank[0]["definition"]
        )
        pin = view["pin"]
        changed = call("withdraw", path, pin, "1")
        try:
            open_player(changed, h)
        except PermissionError:
            pass
        else:
            raise AssertionError("withdrawn scorer allowed")
        assert call("revision", path, pin) == view
        restored = open_player(view, h)
        cfg = bank[-1]["definition"]
        a = f"{cfg['guard']}-{cfg['threshold']}"
        assert games(read(R / "dev.gz"), restored) == read(R / f"practice{h}.gz")[a]
        save(R / f"fit{h}.gz", dict(records=bank, pin=pin, withdrawn=changed["pin"]))
        print(h, pin, a, cfg["scores"], flush=True)


if __name__ == "__main__":
    for h in range(6):
        freeze(h)

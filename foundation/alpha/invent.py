"""Development only. Supplied legal-action labels, Learn INVENT-008 operator search."""

from consumer import Path, item, reopen, save, use, digest, json
import hashlib
import itertools
import random
import shutil
import subprocess
import tempfile
import sys

sys.path.insert(0, "search-study/othello-replay")
from panel import options, apply, start

worker = Path("work/alpha-learn").resolve().parents[2] / "bin/transition"
expected = "98cce0d4abafe7692ab346717dceb6d9c9ddeeba5f5e466bd4825a2df27b5c2a"


def mask(indices):
    return sum(1 << j for j in indices)


def window(moves, training, seen):
    width = 3 if training else 8
    for row in range(8):
        for offset in range(9 - width):
            cells = range(row * 8 + offset, row * 8 + offset + width)
            a, b = [{i for i, j in enumerate(cells) if j in legal} for legal in moves]
            pair = (mask(a), mask(b))
            if training and (pair in seen or max(pair) > 6):
                continue
            if not training and max(pair) <= 6:
                continue
            return dict(
                row=row,
                offset=offset,
                inputs=pair,
                labels=dict(
                    black=mask(a - b),
                    white=mask(b - a),
                    both=mask(a & b),
                    guard=pair[1] if a else 0,
                    reverse=pair[0] if b else 0,
                ),
            )


def generate(seed, training):
    rng = random.Random(seed)
    seen = set()
    for n in range(4096):
        board = start()
        trace = []
        for ply in range(128):
            moves = [options(board, c) for c in "BW"]
            if not any(moves):
                break
            if len(trace) - trace.count(64) >= 16:
                sample = window(moves, training, seen)
                if sample:
                    seen.add(sample["inputs"])
                    yield dict(game=n, seed=seed, path=bytes(trace).hex(), **sample)
                    break
            action = rng.choice(moves[ply % 2]) if moves[ply % 2] else 64
            apply(board, "BW"[ply % 2], action)
            trace.append(action)
        if training and len(seen) == 49:
            return


def query(db, kind, **kw):
    data = dict(op="hierarchy", query=dict(kind=kind, **kw))
    ans = json.loads(
        subprocess.check_output([worker, db], input=json.dumps(data), text=True)
    )
    if not ans["ok"]:
        raise ValueError(ans)
    return ans


def fit(root, train):
    def labels(key):
        return [r["labels"][key] for r in train]

    def initial(name, key):
        return query(
            root / name,
            "editfit",
            tasks=[labels(key)] * 2,
            sets=True,
            feedback=False,
            share=True,
            promote=True,
        )["pin"]

    guard = initial("source", "guard")
    change = query(
        root / "source", "specialise", pin=guard, root=2, answers=labels("reverse")
    )
    edit = query(root / "source", "capture", pin=change["selected"]["pin"], root=2)
    assert edit["ports"] == [1, 0] and edit["local"] and edit["operator"] == ""
    scope = "research/transfer-role-order/no-scoring"
    origins = [str(r["seed"]) + "/" + str(r["game"]) for r in train]
    ledger = reopen(
        root / "transfer",
        [
            item(
                edit,
                scope,
                origins=origins,
                checks=origins,
                complete=True,
                promote=True,
                execute=False,
            )
        ],
    )
    row = ledger["rows"][0]
    assert row["overlap"] == sorted(origins)
    approved = use(row, scope, "promote")
    prior = dict(
        path=str(root / "source"), pin=approved["pin"], program=approved["program"]
    )
    start_pin = initial("target", "black")
    runs = {}
    for goal in ("white", "both"):
        for label, offer in (("fresh", None), ("transfer", prior)):
            db = root / (goal + label)
            shutil.copyfile(root / "target", db)
            trial = query(
                db,
                "specialise",
                pin=start_pin,
                root=2,
                answers=labels(goal),
                prior=offer,
            )
            runs[db.name] = dict(
                selected=trial["selected"],
                visits=trial["visits"],
                trials=trial["trials"],
            )
    return dict(
        source=dict(
            edit=edit,
            visits=change["visits"],
            tried=len(change["trials"]),
            permission_pin=ledger["pin"],
        ),
        start=start_pin,
        runs=runs,
    )


def assess(root, fitted, rows):
    inputs = [r["inputs"] for r in rows]

    def answers(db, pin, idx):
        response = query(root / db, "read", pin=pin, root=idx, inputs=inputs)
        return [a[0] for a in response["answers"]]

    def correct(xs, key):
        return sum(x == r["labels"][key] for x, r in zip(xs, rows, strict=True))

    original = answers("target", fitted["start"], 2)
    assert correct(original, "black") == len(rows)
    scores = {}
    for name, run in fitted["runs"].items():
        goal = "white" if name.startswith("white") else "both"
        assert answers(name, fitted["start"], 2) == original
        pin = run["selected"]["pin"]
        target = answers(name, pin, 2)
        fixed = correct([y & ~x for x, y in inputs], goal)
        scores[name] = dict(
            before=correct(original, goal),
            after=correct(target, goal),
            sibling_retained=correct(answers(name, pin, 1), "black"),
            shared_rewrite_losses=len(rows) - correct(target, "black"),
            fixed_swap=fixed,
            answers=digest(target),
        )
    return dict(
        seed=rows[0]["seed"],
        cases=len(rows),
        unique=len(set(inputs)),
        inputs=digest(rows),
        scores=scores,
    )


def verify(binary, rows, width):
    lines = [f"{r['path']} {8*r['row']+r['offset']} {width}" for r in rows]
    actual = subprocess.check_output([binary], input="\n".join(lines) + "\n", text=True)
    for line, r in zip(actual.splitlines(), rows, strict=True):
        assert list(map(int, line.split())) == list(r["inputs"]) + [
            r["labels"][k] for k in ("black", "white", "both")
        ]


def main(root):
    assert hashlib.sha256(worker.read_bytes()).hexdigest() == expected
    train = sorted(generate(820091, True), key=lambda r: r["inputs"])
    assert [r["inputs"] for r in train] == list(itertools.product(range(7), repeat=2))
    assert len({r["game"] for r in train}) == 49
    binary = root / "masks"
    subprocess.run(
        ["rustc", "--edition=2021", "foundation/alpha/masks.rs", "-o", binary],
        check=True,
    )
    verify(binary, train, 3)
    fitted = fit(root, train)
    runs = fitted["runs"]
    assert runs["whitetransfer"]["selected"]["route"] == "transferred"
    assert runs["bothtransfer"]["trials"][0]["target_errors"] > 0
    for goal in ("white", "both"):
        assert (
            runs[goal + "fresh"]["selected"]["pin"]
            == runs[goal + "transfer"]["selected"]["pin"]
        )
    results = []
    seen = {r["path"] for r in train}
    for seed in (820092, 820093):
        rows = list(itertools.islice(generate(seed, False), 128))
        keys = {r["path"] for r in rows}
        assert len(keys) == 128 and keys.isdisjoint(seen)
        seen.update(keys)
        verify(binary, rows, 8)
        panel = assess(root, fitted, rows)
        assert all(
            x["after"] == x["sibling_retained"] == 128 for x in panel["scores"].values()
        )
        results.append(panel)
    save(
        "invent-othello",
        dict(worker=expected, grid=digest(train), fitted=fitted, panels=results),
    )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir="work") as d:
        main(Path(d).resolve())

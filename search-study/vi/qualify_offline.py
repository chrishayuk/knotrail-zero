"""Private autonomous continuations, persistent history and qualification audit."""

from data import out, w, evidence, snapshot, put, read, records, sha, freeze
from run import parse, tool
from pathlib import Path
import struct
import gzip
import tempfile
import sys
import shutil

dest = out / "continuation"
dest.mkdir(exist_ok=True)
modes = "IWH"


def indices(k):
    split = len(records(k, "learn"))
    qs = records(k, "qualify")
    rows = []
    for game in range(32, 48):
        ids = [split + i for i, r in enumerate(qs) if int(r.split()[0]) == game]
        assert len(ids) >= 8
        rows.extend(ids[j * len(ids) // 16] for j in range(1, 16, 2))
    assert rows == sorted(set(rows))
    return struct.pack("<128I", *rows)


def points(record):
    return sum(map(int, record))


def retain(origin, new):
    return 20 * sum(
        a == b == "2" for a, b in zip(origin, new, strict=True)
    ) >= 19 * origin.count("2")


def read_trial(text, mode, record):
    games = [r.split()[1] for r in text.splitlines() if r.startswith("games ")]
    assert len(games) == 4 and all(
        len(s) == 256 and set(s) <= {"0", "1", "2"} for s in games
    )
    item = parse("\n".join(r for r in text.splitlines() if not r.startswith("games ")))[
        0
    ]
    prev = record[-1]
    if len(record) == 1:
        record[0]["outcomes"] = games[0]
    assert prev["outcomes"] == games[0]
    init = record[0]["outcomes"]
    order = []
    for (j, loss, _, _, _), trial in zip(item["trials"], games[1:], strict=True):
        if mode == "W":
            if points(trial) > points(games[0]):
                order.append((-points(trial), loss, j))
        elif loss < prev["loss"] and (
            mode == "I" or points(trial) >= points(games[0]) and retain(init, trial)
        ):
            order.append((loss, j))
    pick = min(order)[-1] if order else 99
    assert item["selected"] == pick
    item.update(tested=games[1:], outcomes=games[0 if pick == 99 else pick + 1])
    record.append(item)


def fit(k, m, restart=False):
    output = dest / f"{k}-{m}.gz"
    cost = w / f"outcome-{k}-{m}.cost"
    if not restart and output.exists() and cost.exists():
        return
    original = read(snapshot(k, "D", 32))
    with tempfile.TemporaryDirectory(dir=w) as d:
        root = Path(d)
        shutil.copy2(w / "gate", root / "learn")
        checkpoint = dest / f"entry-{m}.gz"
        if restart:
            (root / "state").write_bytes(gzip.decompress(checkpoint.read_bytes()))
            text, _ = tool(root, "vi-show", "state")
        else:
            raw, _ = evidence(k, "D", 32)
            (root / "input").write_bytes(raw)
            (root / "idx").write_bytes(indices(k))
            parent = (
                Path("search-study/iv/results")
                / str(671104 + (k + 1) % 3)
                / "4-1.policy"
            )
            shutil.copyfile(parent, root / "scorer")
            _, estimate = tool(root, "vi-init", "state", "D", "input")
            text, enrol = tool(
                root, "vi-enrol", "state", "idx", "scorer", modes.index(m)
            )
            for f in ["idx", "input", "scorer"]:
                (root / f).unlink()
            if k == 0 and m == "H" and not checkpoint.exists():
                freeze(
                    checkpoint, gzip.compress((root / "state").read_bytes(), mtime=0)
                )
        chain = parse(text)
        assert chain[0]["digest"] == original[0]["digest"]
        timer = []
        for i in range(10):
            assert {f.name for f in root.iterdir()} == {"learn", "state"}
            text, spent = tool(root, "vi-step", "state", 1)
            read_trial(text, m, chain)
            if m == "I":
                for key in ["digest", "loss", "offer", "share", "terms", "selected"]:
                    assert chain[-1][key] == original[i + 1][key]
            timer.append([*spent, (root / "state").stat().st_size])
        put(output, chain)
        if not restart:
            put(
                cost,
                dict(
                    init=[estimate, enrol],
                    cycle=timer,
                    final_gz=len(
                        gzip.compress(
                            (root / "state").read_bytes(), compresslevel=1, mtime=0
                        )
                    ),
                ),
            )
        print(
            k,
            m,
            "accept",
            sum(r["selected"] != 99 for r in chain[1:]),
            "cpu",
            round(sum(v[0] for v in timer), 2),
            flush=True,
        )


if __name__ == "__main__":
    if "reopen" in sys.argv:
        fit(0, "H", True)
    for k in range(12):
        if "all" not in sys.argv and str(k) not in sys.argv:
            continue
        for m in modes:
            fit(k, m)
    if "all" in sys.argv:
        put(
            dest / "freeze.json",
            {
                f.name: sha(f.read_bytes())
                for f in [dest / f"{k}-{m}.gz" for k in range(12) for m in modes]
            },
        )
        if not (dest / "costs.json.gz").exists():
            put(
                dest / "costs.json.gz",
                {
                    f"{k}-{m}": read(w / f"outcome-{k}-{m}.cost")
                    for k in range(12)
                    for m in modes
                },
            )

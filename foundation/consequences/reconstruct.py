"""Offline reconstruction with the independent ray scanner and Rust game rules."""

import sys
import json
import tempfile
import subprocess
from pathlib import Path
from score import read, res

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / "retain"))
from replay import board, legal, step, square  # noqa:E402
from audit import fires, digest, build, tree  # noqa:E402


def verify_fit(fit, h, role, rows):
    panels = {}
    for split, items in [("discovery", rows[:512]), ("qualification", rows[512:])]:
        panels[split] = dict(
            game="Othello",
            source=f"retain/o/{h}/{role}/{split}@{digest(items)}",
            rows=items,
        )
    assert len(rows) == 768 and fit["source"] == digest(panels)
    assert len(fit["steps"]) + 1 == len(fit["pins"])
    for j, (r, e) in enumerate(zip(fit["steps"], fit["model"]["entries"], strict=True)):
        assert [r["base"], r["revision"]] == fit["pins"][j : j + 2]
        q = r["qualification"]
        assert (
            e["accepted"]
            == r["accepted"]
            == (q["improved"] + q["degraded"] >= 8 and q["net"] > 0)
        )


def seals():
    fits = read("programs.gz")
    solo = read("solo.gz")
    for obj, pin in [(fits, "seal"), (solo, "solo-seal")]:
        assert {k: digest(v) for k, v in obj.items()} == json.loads(
            (res / (pin + ".json")).read_text()
        )
    ids = set()
    for k, group in read("lessons.gz").items():
        h, s = k.split("-")
        assert group["pin"] == digest(
            [fits[f"{h}-future{i}"]["model"] for i in range(int(s) + 1, 3)]
        )
        for r in group["rows"]:
            assert r["id"] not in ids
            ids.add(r["id"])
        for mode in ("fixed", "future"):
            name = mode + s if s != "2" else "fixed2"
            rows = [
                dict(
                    id=r["id"],
                    features=r["features"],
                    actions=r["actions"],
                    outcomes=r[mode],
                )
                for r in group["rows"]
            ]
            verify_fit(fits[f"{h}-{mode}{s}"], h, name, rows)
    for h, rows in read("solo-lessons.gz").items():
        for r in rows:
            assert r["id"] not in ids
            ids.add(r["id"])
            r.pop("seed")
        verify_fit(solo[h], h, "solo", rows)
    assert len(ids) == 18432
    print(len(ids), "distinct lessons and all nomination pins checked")
    return fits, solo, ids


def switch(d, p, policy, model):
    a, x = d["observations"][p.hex()]
    if x is None:
        return policy
    slot = x[3:9], x[9:15]
    z = [policy, int(a[0] == a[1]), x[1]] + slot[policy] + slot[policy ^ 1]
    return policy ^ fires(model, z)


def replay(d, i, first, suffix):
    moves = []
    trace = {}
    path = bytes(d["paths"][i])

    def visit(p, b, k, j):
        t = "BW"[len(p) % 2]
        ms = legal(b, t)
        if not ms:
            return b.count("B") > b.count("W"), (
                p[len(path) :],
                b.count("B"),
                b.count("W"),
            )
        if t == "W":
            for m in ms:
                win, end = visit(p + bytes([m]), step(b, t, m), k, j)
                if not win:
                    break
            return win, end
        a, x = d["observations"][p.hex()]
        assert set(a) <= set(ms)
        if x is not None:
            if 1 <= j <= len(suffix):
                k = switch(d, p, k, suffix[j - 1])
            j += 1
        m = a[k]
        trace[" ".join(map(square, p[len(path) :]))] = ("AB"[k], square(m))
        moves.append(m)
        return visit(p + bytes([m]), step(b, t, m), k, j)

    win, (line, black, white) = visit(path, board(path), first, 0)
    assert [int(win), bytes(moves).hex()] == d["proofs"][digest([first, suffix])][i]
    return win, trace, None if win else (" ".join(map(square, line)), black, white)


def verify_exam(d, fits, exe):
    specs = {}

    def register(first, later):
        pin = digest([first, later])
        specs[pin] = first, later
        return pin

    assert d["standalone"] == [register(k, []) for k in range(2)]
    for k, r in d["plans"].items():
        a, b, c = [fits[k + str(i)]["model"] for i in range(3)]
        assert r["initial"] == [switch(d, bytes(p), 1, a) for p in d["paths"]]
        assert r["late"] == register(1, [{"entries": []}, c])
        assert r["pair"] == [register(z, [b, c]) for z in (0, 1)]
    assert specs.keys() == d["proofs"].keys()
    for pin, (k, f) in specs.items():
        tree(exe, d["paths"], d["proofs"][pin])
        for i in range(len(d["paths"])):
            replay(d, i, k, f)
    print(len(specs) * len(d["paths"]), "streams checked in both implementations")


def matches(data, fits, exe):
    cases = []
    for h, stages in data["stages"].items():
        entries = fits[h]["model"]["entries"]
        assert [i for i, _ in stages] == [0] + [
            i + 1 for i, e in enumerate(entries) if e["accepted"]
        ]
        for idx, events in stages:
            model = {"entries": entries[:idx]}
            for other, k in enumerate(events):
                assert k == digest([model, other])
                for root, pair in zip(data["roots"], data["games"][k], strict=True):
                    assert len(pair) == 2
                    for seat, (line, v, n) in enumerate(pair):
                        assert line.startswith(bytes(root).hex())
                        p = bytes.fromhex(line)
                        changed = 0
                        for j in range(len(root) + seat, len(p), 2):
                            r = data["offers"].get(p[:j].hex())
                            if r:
                                a, x = r
                                flag = fires(model, x)
                                assert p[j] == a[flag]
                                changed += flag
                        assert changed == n
    for group in data["games"].values():
        for pair in group:
            for seat, (line, v, n) in enumerate(pair):
                cases.append((line, v * (-1) ** seat))
    scores = subprocess.check_output(
        [exe], input="".join(f"o {line}\n" for line, v in cases), text=True
    )
    assert list(map(int, scores.split())) == [v for line, v in cases]
    print(len(cases), "game logs checked")


def once_check(data, fits, exe):
    records = []
    for h, pairs in data["games"].items():
        for root, pair in zip(data["roots"], pairs, strict=True):
            for seat, (one, repeat) in enumerate(pair):
                assert one[2] == min(1, repeat[2])
                if repeat[2] < 2:
                    assert repeat == one
                first = None
                for cap, (line, v, n) in enumerate([one, repeat]):
                    path = bytes.fromhex(line)
                    assert path.startswith(bytes(root))
                    count = 0
                    for j in range(len(root) + seat, len(path), 2):
                        state = data["offers"].get(path[:j].hex())
                        if state:
                            a, x = state
                            flag = (cap or count == 0) and fires(fits[h]["model"], x)
                            assert path[j] == a[flag]
                            if flag and count == 0:
                                if first is None:
                                    first = path[: j + 1]
                                else:
                                    assert first == path[: j + 1]
                            count += flag
                    assert count == n
                    records.append((line, v * (-1) ** seat))
    outcomes = subprocess.check_output(
        [exe], input="".join(f"o {line}\n" for line, v in records), text=True
    )
    assert list(map(int, outcomes.split())) == [v for _, v in records]
    print(len(records), "one-vs-repeated assignments checked")


if __name__ == "__main__":
    fits, solo, seen = seals()
    with tempfile.TemporaryDirectory() as tmp:
        check = Path(tmp) / "check"
        audit = Path(tmp) / "audit"
        build(check, "two/verify.rs", ["--cfg", "disc"])
        build(audit, "cup/audit.rs")
        for j in range(2):
            d = read(f"exam{j}.gz")
            for path in d["paths"]:
                assert bytes(path).hex() not in seen
                seen.add(bytes(path).hex())
            verify_exam(d, fits, check)
            matches(read(f"matches{j}.gz"), solo, audit)
            once_check(read(f"once{j}.gz"), solo, audit)
        verify_exam(read("historical.gz"), fits, check)
    replica = read("replica.gz")
    assert {k: digest(v) for k, v in replica.items()} == json.loads(
        (res / "replica-seal.json").read_text()
    )
    for h, rows in read("replica-lessons.gz").items():
        for r in rows:
            assert r["id"] not in seen
            seen.add(r["id"])
            r.pop("seed")
        verify_fit(replica[h], h, "solo", rows)
    with tempfile.TemporaryDirectory() as t:
        native = Path(t) / "audit"
        build(native, "cup/audit.rs")
        for j in range(2):
            once_check(read(f"validation{j}.gz"), replica, native)

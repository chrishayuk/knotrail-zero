"""Small independent file/identity audit. Standard library only, no work/ inputs."""

import hashlib
import csv
from measure import out, load, interval


def integrity():
    for folder, n in [
        ("", 312),
        ("confirm/", 685),
        ("continuation/", 36),
        ("payback/", 386),
        ("prefix/", 6),
        ("bridge/", 60),
        ("screen/", 36),
    ]:
        lock = load(folder + "freeze.json")
        assert len(lock) == n
        for name, digest in lock.items():
            f = (
                out / folder / name
                if name not in ("donor", "placebo")
                else out
                / "confirm"
                / ("h0-" + ("prior" if name == "donor" else "placebo") + ".gz")
            )
            if folder == "bridge/" and name.startswith("payback/"):
                f = out / name
            assert hashlib.sha256(f.read_bytes()).hexdigest() == digest
        print("locked", folder or "initial", n)
    for folder, histories in [("", 12), ("confirm/", 36)]:
        raw = load(folder + "edge.json.gz")
        for h in range(histories):
            for method, arm in [("vi-cut", "A"), ("vi-retain", "P")]:
                snapshot = load(
                    f"confirm/h{h}-{arm}.gz" if folder else f"run-{h}-{arm}-32.json.gz"
                )
                assert [x[1] for x in raw[str(h)][method]] == [
                    s["digest"] for s in snapshot[1:]
                ]
        print("edges", histories)
    evidence = load("confirm/parity.json.gz")
    for k, c in enumerate(evidence):
        for m, op in [("A", "vi-cut"), ("P", "vi-retain")]:
            assert c[m]["revision"] == raw[str(k)][op][1][0]
    print(
        "matched all primary move paths",
        sum(d[m]["decisions"] for d in evidence for m in d),
    )
    for k in range(12):
        original = load(f"run-{k}-D-32.json.gz")
        restored = load(f"continuation/{k}-I.gz")
        for a, b in zip(original, restored, strict=True):
            for field in ["terms", "digest", "loss", "share", "offer", "selected"]:
                assert a.get(field) == b.get(field)
    for k in range(48):
        old = load(f"payback/{k}-A.gz")[0]
        assert all(
            load(f"payback/{k}-{x}.gz")[0]["digest"] == old["digest"]
            for x in ["F", "Q14", "F14", "G", "R", "S"]
        )
    print("initial scores and imitation control OK")


def trajectory(folder, history_count):
    groups = {}
    with (out / folder / "trajectory.csv").open() as f:
        for t in csv.DictReader(f):
            groups.setdefault((int(t["k"]), t["arm"]), []).append(t)
    assert {k for k, m in groups} == set(range(history_count))
    total = 0
    for k in range(history_count):
        d = load(f"{folder}proof-{k}.gz")
        for h, m in groups:
            if h != k:
                continue
            ever = set()
            for i, t in enumerate(groups[h, m]):
                assert i == int(t["cycle"])
                j = d["names"].index(f"{m}.{i}")
                now = {p for p, (_, r) in enumerate(d["rows"]) if r[2 * j + 1] == 1}
                if i == 0:
                    old = ever = prev = now
                hold = folder == "continuation/"
                assert len(old & now) == int(t["held" if hold else "retained"])
                assert len(now) == int(t["current" if hold else "guarantees"])
                assert len(now - ever) == int(t["first"])
                assert len(prev - now) == int(t["lost_now" if hold else "loss"])
                assert len((now - prev) & ever) == int(
                    t["recovered" if hold else "recovery"]
                )
                total += 1
                prev = now
                ever = ever | now
    print("verified identity transitions including starts", folder or "initial", total)


def matches():
    for folder, panels, players in [
        ("", 12, 18),
        ("confirm/", 36, 19),
        ("continuation/", 12, 4),
        ("payback/", 48, 9),
        ("prefix/", 6, 13),
        ("single/", 36, 2),
        ("bridge/", 12, 5),
        ("screen/", 36, 1),
    ]:
        margins = load(folder + "margins.json.gz")
        for k in range(panels):
            h = margins[str(k)]
            assert len(h) == players and all(
                len(x) == 256 and max(map(abs, x)) <= 64 for x in h.values()
            )
        print("completed games", folder or "initial", panels * players * 256)

    def score(k, m):
        v = primary[str(k)][m]
        return (v.count(0) * 0.5 + sum(x > 0 for x in v)) * 100 / 256

    rerun = load("replay.json")
    assert len(rerun["sha256"]) == 36
    for k in range(36):
        q = load(f"confirm/games-{k}.gz")
        cols = [q["names"].index(name) for name in ("P.2", "A.2")]
        paths = [[row[j] for j in cols] for row in q["rows"]]
        assert 2 * len(paths) == rerun["games_per_history"] == 512
        assert (
            hashlib.sha256(str(paths).encode()).hexdigest() == rerun["sha256"][str(k)]
        )
    print("independent rebuild matched 18,432 primary games")
    primary = load("confirm/margins.json.gz")
    for index in range(2):
        a = [
            score(k, "P.2") - score(k, "A.2")
            for k in range(index * 18, index * 18 + 18)
        ]
        result = load("confirm/comparisons.json.gz")["P.2-A.2"][index]
        assert result["learner_panel"] == interval(a)
        print("P−A paired mean and interval", interval(a))


if __name__ == "__main__":
    integrity()
    for scope, n in [("", 12), ("confirm/", 36), ("continuation/", 12)]:
        trajectory(scope, n)
    matches()
    for h in range(6):
        runs = load(f"prefix/lineage-{h}.gz")
        seen = set()
        proof = load(f"prefix/proof-{h}.gz")
        with (out / "prefix/trajectory.csv").open() as f:
            seq = [v for v in csv.DictReader(f) if int(v["lineage"]) == h]
        assert len(seq) == 11
        for i, row in enumerate(seq):
            idx = proof["names"].index(f"fork{i}")
            won = {j for j, (_, v) in enumerate(proof["rows"]) if v[2 * idx + 1] == 1}
            if i == 0:
                first = prev = won
            assert [
                len(won),
                len(first & won),
                len(prev - won),
                len(won - seen) if i else 0,
                len((won - prev) & seen),
            ] == [
                int(row[k]) for k in ("current", "held", "lost", "first", "recovered")
            ]
            seen |= won
            prev = won
        assert (
            len({runs[f"fork{i}"]["states"][-1]["digest"] for i in range(6, 11)}) == 1
        )
    checked = 0
    for h in range(12):
        rows = [load(f"bridge/{h}-{arm}.gz") for arm in ("reuse", "sham", "flat")]
        assert all(row["pairs"] == rows[0]["pairs"] for row in rows)
        assert len({row["history"][0]["digest"] for row in rows}) == 1
        for row in rows:
            assert all(t[5] == 0 for t in row["history"][0]["terms"])
            checked += row["scores"]
    print("verified six plateaus and transferred initial graphs", checked)

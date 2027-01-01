"""Whole-path lab use on frozen policies. No outcomes enter the selector."""

from consumer import call, Path, item, reopen, save, use, digest, json
import sys
import tempfile
import subprocess


def compare(ids, before, after):
    data = [list(zip(ids, x, strict=True)) for x in (before, after)]
    return json.loads(
        subprocess.check_output(
            ["target/debug/examples/foundation", "qualify"],
            text=True,
            input=json.dumps(data),
        )
    )


def retention(root):
    sys.path.insert(0, "foundation/retain")
    import replay
    from tables import read

    items = []
    for h, fit in sorted(read("o-fits.gz").items()):
        items += [
            item(
                dict(
                    start=fit["start"],
                    model=fit["model"],
                    source=fit["source"],
                    tip=fit["pins"][-1],
                ),
                f"retain/{h}/six-empty/visible",
            ),
            item(
                dict(allow_agreement=True),
                f"retain/{h}/six-empty/invisible",
                parents=[2 * int(h)],
            ),
        ]
    ledger = reopen(root / "fits", items)
    paths, ids, old, new = [], [], [], []
    for j in (0, 1):
        data, fits = replay.evidence(j)
        for h in range(6):
            policy, release = ledger["rows"][2 * h : 2 * h + 2]
            fits[str(h)] = use(policy, f"retain/{h}/six-empty/visible")
            enabled = use(release, f"retain/{h}/six-empty/invisible")["allow_agreement"]
            for i in range(512):
                ids.append(f"{h}/{j}/{i}")
                for permit, target in [(False, old), (enabled, new)]:
                    win, choices, loss = replay.examine(
                        j, i, h, "learn" if permit else "visible"
                    )
                    target.append(int(win))
                    if j == 0 and i == 194 and h < 2:
                        assert choices["F8 F1"] == ("B" if permit else "A", "H1")
                        assert win == (permit == (h == 0))
                        paths.append(
                            dict(
                                history=h,
                                allow=permit,
                                win=win,
                                refutation=loss,
                                h1=choices["F8 F1"],
                                next=choices["F8 F1 H1 A5"],
                            )
                        )
    assert all(replay.examine(mode=m)[0] for m in ("A", "B"))
    result = compare(ids, old, new)
    assert (result["improved"], result["degraded"]) == (23, 29)
    save(
        "learn-transitions",
        dict(
            pin=ledger["pin"],
            witnesses=paths,
            matched=result,
            outcomes=digest([ids, old, new]),
        ),
    )


def coexistence(root):
    sys.path.insert(0, "foundation/coexist")
    from replicate import library
    from route import choose_path
    from players import load, out, sign
    from budget import compare as controls

    data = load(out / "replica.gz")
    rows = data["rows"]
    programs = library()
    assert list(programs) == data["paths"]
    scope = "coexist/8-lines/persistent/first-tie"
    items = [item(dict(policy=v, path=k), scope) for k, v in programs.items()]
    ledger = reopen(root / "paths", items)
    indices = [data["paths"].index(use(x, scope)["path"]) for x in ledger["rows"]]
    assert indices == list(range(8))
    ids = [r["root"] for r in rows]
    assert len(set(ids)) == len(ids) == 2048

    def play(r, allowed):
        scores = [sum(map(sign, r["margins"][i][:8])) for i in allowed]
        return allowed[choose_path(scores)]

    def assess(allowed):
        paths = [play(r, allowed) for r in rows]
        wins = [r["proofs"][p][0] for r, p in zip(rows, paths, strict=True)]
        return wins, digest(paths)

    expected = load(out / "replication.json")["prefix"]["8"]
    prefix = []
    start = old = assess(indices[:1])[0]
    for i, ref in enumerate(expected):
        wins, route = assess(indices[: i + 1])
        q = compare(ids, old, wins)
        assert (
            sum(wins) == ref["wins"]
            and q["improved"] == ref["gains"]
            and q["degraded"] == 0
        )
        prefix.append(
            dict(path=ref["path"], wins=sum(wins), gained=q["improved"], routes=route)
        )
        old = wins
    total = compare(ids, start, old)
    assert (total["improved"], total["degraded"]) == (94, 0)
    changed = call("withdraw", root / "paths", ledger["pin"], "6")
    assert changed == call("read", root / "paths")
    assert changed["rows"][6]["execute"] is None
    active = []
    for i, row in enumerate(changed["rows"]):
        if i != 6:
            assert row == ledger["rows"][i]
            active.append(data["paths"].index(use(row, scope)["path"]))
    fewer, _ = assess(active)
    diff = compare(ids, old, fewer)
    restored = call("revision", root / "paths", ledger["pin"])
    assert restored == ledger
    replay = [data["paths"].index(use(row, scope)["path"]) for row in restored["rows"]]
    assert assess(replay) == (old, prefix[-1]["routes"])
    save(
        "learn-withdraw",
        dict(
            before=ledger["pin"],
            after=changed["pin"],
            remaining=active,
            wins=sum(fewer),
            change=diff,
            restored=restored["pin"],
        ),
    )
    control = controls(rows)
    assert control == load(out / "budget.json")
    save(
        "learn-coexistence",
        dict(
            pin=ledger["pin"],
            prefix=prefix,
            total=total,
            acquired=[i for i, (a, b) in enumerate(zip(start, old)) if b > a],
            equal_count={
                k: x["baseline"] for k, x in control.items() if k.startswith("64-")
            },
        ),
    )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir="work") as d:
        {"retain": retention, "coexist": coexistence}[sys.argv[1]](Path(d))

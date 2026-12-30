"""Check attribution and count signatures with one frozen reference per history."""

from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from curriculum import (
    out,
    work,
    methods,
    viii,
    read,
    put,
    source,
    sha,
    identity,
    write_panel,
    panel_models,
    invoke,
    home,
)
from measure import interval


def audit(h, m, rows):
    tip = source(h)["hist"][-1]
    old = read(viii / f"exchange/course-{h}.gz")
    checks = (home / f"{36 + h}-check.txt").read_bytes().splitlines()
    with TemporaryDirectory(dir=work) as d:
        panel = Path(d) / "versions"
        assert len(rows) == 10
        for j, r in enumerate(rows):
            assert (r["history"], r["lesson"], r["method"]) == (h, j, m)
            assert r["recipient"] == tip["pin"] and r["recipient_model"] == identity(
                tip["terms"]
            )
            write_panel(h + 1, panel_models(h, tip["terms"]), panel)
            assert r["panel"] == sha(panel.read_bytes())
            assert r["prior"] == (identity(rows[j - 1]) if j else None)
            assert r["qualification"] == sha(b"\n".join(checks[j::10][:72]))
            assert r["evidence"] == identity(r["records"])
            if m == "replay":
                g = (
                    source(h)["hist"][-1]
                    if not j
                    else old[j - 1]["fits"]["on"]["after"]
                )
                assert r["generator"] == g["pin"] and r["generator_model"] == identity(
                    g["terms"]
                )
                assert r["records"] == [a for path, a, b in old[j]["traces"]]
            else:
                for g, dec in enumerate(r["decisions"]):
                    assert (
                        r["routes"][g][dec["choice"]]
                        == bytes(v[0] for v in r["records"][g]).hex()
                    )
                    if dec["score"] is not None:
                        assert max(dec["score"]) == dec["score"][dec["choice"]]
            tip = r["fit"]["after"]


def compare(h):
    with TemporaryDirectory(dir=work) as d:
        panel = Path(d) / "entry"
        write_panel(h + 1, panel_models(h, source(h)["hist"][-1]["terms"]), panel)

        def fixed(states):
            lines = invoke(
                panel, "observe", [(a, b, 910123, 0) for a, b in states]
            ).splitlines()
            assert len(lines) == len(states)
            return set(int(line.split()[7]) for line in lines)

        test = fixed([(a, b) for _, a, b in read(out / "ordinary.gz")])
        end = fixed([(a, b) for _, a, b in read(out / "end.json.gz")])
        arms = {}
        masks = {}
        origins = []
        for m in methods:
            seq = read(out / f"{m}-{h}.gz")
            audit(h, m, seq)
            boards = [(v[1], v[2]) for r in seq for game in r["records"] for v in game]
            assert len(boards) == 1200
            masks[m] = fixed(boards)
            stats = dict(
                states=len(set(boards)),
                distinct=len(masks[m]),
                ordinary=len(masks[m] & test),
                end=len(masks[m] & end),
            )
            if m != "replay":
                choices = [d for r in seq for d in r["decisions"]]
                count = Counter(d["choice"] for d in choices)
                stats.update(
                    source=[count[i] for i in range(4)],
                    dissent=sum(d["x"][d["choice"]][1] for d in choices),
                    challenged=sum(d["x"][d["choice"]][2] for d in choices),
                )
                if m == "self":
                    origins = [v for r in seq for v in r["records"]]
                if m == "random":
                    sample = [v for r in seq for v in r["records"]]
                    assert all(
                        a[0][1:] == b[0][1:]
                        for a, b in zip(origins, sample, strict=True)
                    )
                    delta = [a[0][0] != b[0][0] for a, b in zip(origins, sample)]
                    assert delta == [
                        a[1][1:3] != b[1][1:3] for a, b in zip(origins, sample)
                    ]
            arms[m] = stats
        gap = masks["replay"] - masks["self"]
        for m in methods:
            arms[m]["returned"] = len(gap & masks[m])
        return dict(
            arms=arms,
            gap=sorted(gap),
            test=len(test),
            end=len(end),
            diverged=sum(delta),
        )


if __name__ == "__main__":
    lock = read(out / "lock.json")
    assert all(
        sha((out / name).read_bytes()) == digest for name, digest in lock.items()
    )
    stats = []
    for h in range(12):
        f = work / f"exposure-{h}.json"
        if not f.exists():
            put(f, compare(h))
        stats.append(read(f))
        print(h, flush=True)
    put(out / "exposure.gz", stats)
    summary = {}
    for m in methods:
        data = [v["arms"][m] for v in stats]
        summary[m] = {
            k: interval([r[k] for r in data]) for k in data[0] if k != "source"
        }
        if m != "replay":
            summary[m]["source"] = [sum(t) for t in zip(*(r["source"] for r in data))]
    put(out / "coverage.json", summary)

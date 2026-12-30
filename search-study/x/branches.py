"""Single-offer graph acquisition. No privileged assessment or solver input."""

import random
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path
from statistics import mean, stdev
from inputs import (
    out,
    lab,
    read,
    put,
    sha,
    identity,
    cpu,
    source,
    arms,
    stages,
    pack,
    table_raw,
    apply,
    board,
    options,
    write_panel,
)
from curriculum import section, initialise, Repo, basis, batch


def design(h, j, lesson):
    seed = 103000000 + 100 * h + j
    lines = [
        " ".join(map(str, [i, 0, x, y, *v])).encode()
        for i, ((_, x, y), v) in enumerate(
            zip(lesson["examples"], lesson["labels"], strict=True)
        )
    ]
    assert len(lines) == 192
    data = pack(h + 1, lines) + b"".join(
        section(v)
        for v in (
            struct.pack("<I", 120),
            struct.pack("<I", seed),
            table_raw(h + 1),
            b"",
            b"",
            b"",
        )
    )
    return (
        data,
        random.Random(seed).sample(basis, 32),
        [(x, y) for _, x, y in lesson["examples"]],
    )


def proposal(h, setup, terms, gated=False):
    data, coords, states = setup
    menu = [
        (a, b, len(terms) - 8 + i % 8 if gated else -1)
        for i, (a, b) in enumerate(coords)
    ]
    raw = initialise(data, menu, terms)
    with tempfile.TemporaryDirectory(dir=lab) as d:
        repo = Repo(d)
        shutil.copy2(lab / "learn", Path(d) / "learn")
        entry = repo.start(raw)
        before, ordinary = repo.step()
        full = repo.sense("vi-x-offer")
        assert entry["pin"] == before[0] and full["pin"] == ordinary["trials"][0][-1]
        assert full["loss"] == ordinary["trials"][0][1]
        assert full["terms"][:-8] == entry["terms"]
        assert [row[1:4] + row[5:] for row in terms] == [
            row[1:4] + row[5:] for row in entry["terms"]
        ]
        assert [row[1:4] + row[5:] for row in full["terms"][-8:]] == ordinary["offer"]
        raw_scores, _ = batch(h, dict(old=terms, new=full["terms"]), "scores", states)
        data = [int(v) for line in raw_scores for v in line.split()[1:]]
        for k, s in enumerate([entry, full]):
            assert sha(struct.pack(f"<{len(data)//2}i", *data[k::2])) == s["digest"]
        return (
            dict(
                source=identity(terms),
                material=sha(raw),
                entry=entry["pin"],
                before=entry["loss"],
                digest=entry["digest"],
                trial=full,
                all_trials=ordinary["trials"],
                native_choice=ordinary["selected"],
                scores=len(data),
                gated=gated,
            ),
            repo.cost,
        )


def arena(h, items, roots):
    assert next(iter(items)) == "entry"
    with tempfile.TemporaryDirectory(dir=lab) as d:
        file = Path(d) / "panel"
        write_panel(h + 1, items, file)
        body = "".join(f"{a} {b}\n" for _, a, b in roots)
        lines = subprocess.check_output(
            [lab / "play", file], text=True, input=body
        ).splitlines()
    paths = [line.split() for line in lines]
    assert len(paths) == len(roots) and all(len(r) == 2 * len(items) for r in paths)
    scores = finish(list(items), roots, paths)
    return dict(names=list(items), rows=paths, scores=scores)


def finish(names, roots, paths):
    scores = {m: [] for m in names}
    for root, row in zip(roots, paths, strict=True):
        b, c = board(root)
        assert c == "B" and row[0] == row[1]
        results = {}
        for path in set(row):
            x = list(b)
            for t, m in enumerate(bytes.fromhex(path)):
                apply(x, "BW"[t % 2], m)
            assert all(not options(x, side) for side in "BW")
            results[path] = (x.count("B") > x.count("W")) - (
                x.count("B") < x.count("W")
            )
        for i, name in enumerate(names):
            scores[name].append(2 + results[row[2 * i]] - results[row[2 * i + 1]])
    assert set(scores["entry"]) == {2}
    return scores


def compare(scores, a, b):
    return [x - y for x, y in zip(scores[a], scores[b], strict=True)]


def decide(j, arm, rec, scores, pending):
    gap = compare(scores, arm + "+", arm)
    if arm == "defer":
        now = sum(gap[:16])
        if pending:
            more = sum(compare(scores, "waiting", arm)[16:])
            if more > 0 and pending["first"] + more > 0:
                return dict(
                    take=j - 1, offer="superseded", prior="qualified", confirmation=more
                )
        return dict(
            take=None,
            offer="suspended" if now >= 0 else "rejected",
            first=now,
            prior="rejected" if pending else None,
            confirmation=more if pending else None,
        )
    ok = {
        "always": any(t[-1] for t in rec["trial"]["terms"][-8:]),
        "predict": rec["trial"]["loss"] < rec["before"],
        "behaviour": sum(gap) > 0,
        "cautious": mean(gap) > 2.040 * stdev(gap) / len(gap) ** 0.5,
    }[arm]
    return dict(take=j if ok else None, offer="qualified" if ok else "rejected")


def muted(terms):
    return terms[:-8] + [v[:-1] + [0] for v in terms[-8:]]


def develop(h, setup, entry, parent, base):
    silent = muted(parent)
    reuse, c1 = proposal(h, setup, silent, True)
    intact, c2 = proposal(h, setup, parent)
    assert reuse["digest"] == base["digest"]
    return (
        dict(reuse=reuse, intact=intact, base=base["trial"]["pin"], first=parent),
        c1 + c2,
    )


def study(h):
    target = out / f"lesson-{h}.gz"
    assert sha(target.read_bytes()) == read(out / "input-lock.json")[target.name]
    entry = source(h)["hist"][-1]["terms"]
    active = {m: entry for m in arms}
    rounds = []
    pending = None
    costs = []
    for j, lesson in enumerate(read(target)):
        t = cpu()
        setup = design(h, j, lesson)
        proposals = {}
        refs = {}
        costs_native = []
        for m in arms:
            key = identity(active[m])
            if key not in proposals:
                proposals[key], cost = proposal(h, setup, active[m])
                costs_native += cost
            refs[m] = key
        if j == 0:
            first = proposals[refs["always"]]["trial"]["terms"]
        if j == 1:
            # Both developmental controls use identical second-lesson evidence.
            key = identity(entry)
            if key not in proposals:
                proposals[key], cost = proposal(h, setup, entry)
                costs_native += cost
            forks, cost = develop(h, setup, entry, first, proposals[key])
            costs_native += cost
        items = {
            "entry": entry,
            **active,
            **{m + "+": proposals[refs[m]]["trial"]["terms"] for m in arms},
        }
        if pending:
            items["waiting"] = pending["terms"]
        fitted = cpu()
        games = arena(h, items, lesson["private"])
        decisions = {
            m: decide(j, m, proposals[refs[m]], games["scores"], pending) for m in arms
        }
        for m, act in decisions.items():
            if act["take"] is not None:
                active[m] = items[m + "+" if act["take"] == j else "waiting"]
        d = decisions["defer"]
        pending = (
            dict(first=d["first"], terms=items["defer+"])
            if d["offer"] == "suspended"
            else None
        )
        rounds.append(
            dict(
                j=j,
                prior=identity(rounds[-1]) if rounds else None,
                input=identity(lesson),
                refs=refs,
                proposals=proposals,
                games=games,
                decisions=decisions,
                after={m: identity(x) for m, x in active.items()},
            )
        )
        costs.append(dict(fit=fitted - t, play=cpu() - fitted, native=costs_native))
    return dict(entry=source(h)["hist"][-1]["pin"], rounds=rounds, forks=forks), costs


if __name__ == "__main__":
    for h in range(12):
        f = lab / f"study-{h}.json"
        if not f.exists():
            data, costs = study(h)
            put(out / f"study-{h}.gz", data)
            put(f, costs)
        print(h, flush=True)
    files = [*out.glob("lesson-*.gz"), *out.glob("study-*.gz")]
    assert len(files) == 24
    put(out / "lock.json", {f.name: sha(f.read_bytes()) for f in files})
    if not (out / "cpu.gz").exists():
        put(
            out / "cpu.gz",
            [
                dict(
                    inputs=read(lab / f"input-{h}.json"),
                    steps=read(lab / f"study-{h}.json"),
                )
                for h in range(12)
            ],
        )

"""No training imports that read labels. Reopen only fully sealed fits."""

from learners import (
    methods,
    games,
    histories,
    blocks,
    file,
    frozen,
    lab,
    load,
    write,
    sha256,
)
from evidence import initial, remember, sample, key, Random, replay, pair
from assess import match, alternatives, candidate
from world import names, ask
from pathlib import Path
import json
import subprocess
import statistics
from functools import lru_cache

root_board = lru_cache(2048)(replay)


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def check_seal():
    sealed = load(lab / "sealed.json")
    assert sealed == load(Path(__file__).parent / "results/sealed.json")
    assert len(sealed) == len(games) * histories * len(methods)
    for name, value in sealed.items():
        assert sha256((lab / name).read_bytes()).hexdigest() == value


def earlier_othello():
    for study, panels in (
        ("coexist", ("first", "second", "replica")),
        ("refute", ("first", "second")),
    ):
        for name in panels:
            data = load(Path("foundation") / study / "results" / (name + ".gz"))
            rows = data["rows"] if name == "replica" else data
            if len(rows) != 2048:
                raise ValueError(f"incomplete exclusion panel {study}/{name}")
            yield from rows


def prepare(g):
    seen, blocked = initial(g)
    for h in range(histories):
        for j in range(blocks):
            remember(g, seen, load(file(g, h, j)))
    if g == "o":
        for row in earlier_othello():
            seen.add(key(g, replay(g, bytes.fromhex(row["root"]))))
    for j in range(2):
        rng = Random(9320000 + 100 * games.index(g) + j)

        def draw(mode):
            p, b = sample(g, rng, seen, blocked, mode)
            seen.add(key(g, b))
            return p

        starts = [draw(6 if g == "c" else 8 + 8 * (i % 2)) for i in range(128)]
        ends = [draw("end") for _ in range(512)]
        write(lab / f"{g}{j}-panel.json", dict(starts=starts, ends=ends))


def proof(g, p, program):
    from world import moves, advance, outcome

    stream = []

    def visit(b, t, side):
        legal = moves(g, b)
        if not legal:
            return outcome(g, b) == side
        if side == -1:
            return all(visit(advance(g, b, a), t + (a,), 1) for a in legal)
        a, x = alternatives(g, b, t)
        if x is None:
            k = 0
        elif program == "root-only":
            k = int(t == p)
        elif program is None:
            k = 1
        elif isinstance(program, list):
            k = int(all(candidate(m, x) for m in program))
        else:
            k = candidate(program, x)
        stream.append(a[k])
        return visit(advance(g, b, a[k]), t + (a[k],), -1)

    flag = visit(root_board(g, p), p, 1)
    return [int(flag), bytes(stream).hex()]


def certify(g, paths, program):
    if program != "root-only":
        program = canonical(program)
    f = lab / (g + "-" + digest([program, paths]) + ".proof.gz")
    rows = load(f) if f.exists() else [proof(g, p, program) for p in paths]
    lines = "".join(
        bytes(p).hex() + " " + stream + "\n"
        for p, (_, stream) in zip(paths, rows, strict=True)
    )
    checked = subprocess.check_output([f"work/f2/verify-{g}"], text=True, input=lines)
    assert list(map(int, checked.split())) == [flag for flag, _ in rows]
    if not f.exists():
        write(f, rows)
    return {i for i, (flag, _) in enumerate(load(f)) if flag}


def trajectory(base, sets):
    current = base
    ever = base.copy()
    steps = []
    for new in sets:
        steps.append(
            dict(
                held=sorted(current & new),
                lost=sorted(current - new),
                acquired=sorted(new - ever),
                recovered=sorted((new - current) & ever),
                total=len(new),
                lost_from_base=sorted(base - new),
                gained_from_base=sorted(new - base),
            )
        )
        current = new
        ever = ever | new
    return steps


def endgames(g, j):
    paths = [tuple(p) for p in load(lab / f"{g}{j}-panel.json")["ends"]]
    base = certify(g, paths, dict(game=names[g], entries=[]))
    other = certify(g, paths, None)
    rng = Random(9330000 + games.index(g) * 2 + j)
    probes = [pair(g, root_board(g, p), p, rng) for p in paths]
    full = {i for i, y in enumerate(probes) if sum(y[1::2]) > sum(y[::2])}
    witness = {
        i
        for i, y in enumerate(probes)
        if any(u <= 0 and v == 1 for u, v in zip(y[::2], y[1::2]))
    }
    assert not (base & (full | witness))
    result = dict(
        base=sorted(base),
        first=sorted(certify(g, paths, "root-only")),
        alternative=sorted(other),
        probes=probes,
        strict=sorted(base | (other & full)),
        verified_gate=sorted(base | (other & witness)),
    )
    for h in range(histories):
        final = {}
        for m in methods:
            fit = load(frozen(g, h, m))
            final[m] = fit["programs"][-1]
            sets = [certify(g, paths, prog) for prog in fit["programs"][1:]]
            result[f"{m}{h}"] = trajectory(base, sets)
        combined = [final["incremental"], final["refute"]]
        result[f"conjunction{h}"] = trajectory(base, [certify(g, paths, combined)])
        switches = set()
        for i, p in enumerate(paths):
            _, x = alternatives(g, root_board(g, p), p)
            if x is not None and candidate(final["distilled"], x):
                switches.add(i)
        result[f"commit{h}"] = trajectory(
            base, [(base - switches) | (other & switches)]
        )
        print(g, j, h, "endgame replayed", flush=True)
    write(lab / f"{g}{j}-outcomes.gz", result)


def canonical(prog):
    # Keep full traces in the frozen fits. Identical execution can share games.
    if isinstance(prog, list):
        terms = [canonical(m) for m in prog]
        return next((m for m in terms if not m["entries"]), terms)
    if prog is None:
        return None
    used = {}
    entries = []
    for i, e in enumerate(prog["entries"]):
        if e["accepted"]:
            r = e["rule"]
            parent = r["parent"]
            used[i] = len(entries)
            entries.append(
                dict(e, rule=dict(r, parent=None if parent is None else used[parent]))
            )
    return dict(game=prog["game"], entries=entries)


def contest(g, j, head=False):
    starts = load(lab / f"{g}{j}-panel.json")["starts"]
    # Checkpoint paired matches. Equal seeds across players, distinct across panels.
    rival = "arena" if g == "c" else "uct300"
    if head:
        rival = "direct"
    players = {"base": dict(game=names[g], entries=[]), "alternative": None}
    for h in range(histories):
        for m in methods:
            players[f"{m}{h}"] = load(frozen(g, h, m))["programs"][-1]
    for h in range(histories):
        players[f"conjunction{h}"] = [players[f"incremental{h}"], players[f"refute{h}"]]
    summary = {}
    for name, prog in players.items():
        prog = canonical(prog)
        scores = []
        for i, r in enumerate(starts):
            path = tuple(r)
            f = lab / f"{g}{j}-{rival}-{digest(prog)}-{i}.game"
            if not f.exists():
                root = root_board(g, path)
                gameset = [
                    match(g, root, path, prog, rival, 30000 + 128 * j + i, seat)
                    for seat in (0, 1)
                ]
                write(f, dict(root=r, pair=gameset))
            receipt = load(f)
            assert receipt["root"] == r
            assert len(receipt["pair"]) == 2
            for seat, (line, v) in enumerate(receipt["pair"]):
                assert line.startswith(
                    "".join(map(str, path)) if g == "c" else bytes(path).hex()
                )
                assert int(ask(["work/cup/audit"], g + " " + line)) == v * (-1) ** seat
            scores.append(50 + 25 * sum(v for _, v in receipt["pair"]))
        deltas = [
            x - y
            for x, y in zip(
                scores, summary.get("base", {}).get("pairs", scores), strict=True
            )
        ]
        diff = statistics.mean(deltas)
        radius = 1.96 * statistics.stdev(deltas) / len(deltas) ** 0.5
        summary[name] = dict(
            pairs=scores,
            score=statistics.mean(scores),
            delta=diff,
            ci=[diff - radius, diff + radius],
        )
        print(g, j, name, summary[name]["score"], flush=True)
    write(lab / f"{g}{j}-{rival}.json", summary)


if __name__ == "__main__":
    check_seal()
    for g in games:
        prepare(g)
    for phase in (endgames, contest):
        for j in range(2):
            for g in games:
                phase(g, j)

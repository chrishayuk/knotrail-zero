"""Four lessons. The control receives an exact copy of the intact learner's evidence."""

import random
import tempfile
import subprocess
import struct
from forks import read, put, sha, lab, dest, source, section, initialise, Repo
from economy import home
from follow import cpu
from screen_parents import basis
from examine import write_panel, samples, state, batch
from data import pack, table_raw
from panel import options, apply, start


def collect(h, j, items):
    seed = 81000000 + 100 * h + j
    with tempfile.TemporaryDirectory(dir=lab) as d:
        panel = lab.__class__(d) / "panel"
        write_panel(h + 1, {"on": items["on"], "own": items["own"]}, panel)
        roots = samples(False, 12, seed, set())
        traces = []
        for g, (path, a, b) in enumerate(roots):
            line = f"{a} {b} {seed * 100 + g}\n"
            data = subprocess.check_output(
                [lab / "port/lesson", panel], input=line, text=True
            ).splitlines()
            assert data[-1] == "end" and len(data) == 21
            sides = []
            for branch in [0, 1]:
                board = start()
                turn = 0
                for m in bytes.fromhex(path):
                    apply(board, "BW"[turn % 2], m)
                    turn += 1
                visits = []
                for k, row in enumerate(data[branch * 10 : branch * 10 + 10]):
                    t, ply, chosen, x, y, *actions = map(int, row.split())
                    if not options(board, "BW"[turn % 2]):
                        apply(board, "BW"[turn % 2], 64)
                        turn += 1
                    side = "BW"[turn % 2]
                    assert (t, ply) == (branch, k) and (x, y) == state(board, side)
                    assert actions[::2] == options(board, side)
                    assert sum(actions[1::2]) == 63
                    visits.append([chosen, x, y, *actions])
                    apply(board, side, chosen)
                    turn += 1
                sides.append(visits)
            traces.append([path, *sides])
    return traces


def lesson(h, j, terms, stream, private):
    lines = [
        " ".join(map(str, [g, k, *r[1:]])).encode()
        for g, game in enumerate(stream)
        for k, r in enumerate(game)
    ]
    seed = 81600000 + 100 * h + j
    base = pack(h + 1, lines + private) + b"".join(
        section(v)
        for v in (
            struct.pack("<I", len(lines)),
            struct.pack("<I", seed),
            table_raw(h + 1),
            b"",
            b"",
            b"",
        )
    )
    coords = [(a, b, -1) for a, b in random.Random(seed).sample(basis, 32)]
    raw = initialise(base, coords, terms)
    with tempfile.TemporaryDirectory(dir=lab) as d:
        r = Repo(d)
        entry = r.start(raw)
        assert [t[1:4] + t[5:] for t in terms] == [
            t[1:4] + t[5:] for t in entry["terms"]
        ]
        before, after = r.step()
        assert (
            before[0] == entry["pin"]
            and r.sense("vi-show")["digest"] == after["digest"]
        )
        values, _ = batch(
            h,
            {"old": terms, "new": after["terms"]},
            "scores",
            [x.split()[2:4] for x in map(bytes.decode, lines + private)],
        )
        scores = [int(a) for line in values for a in line.split()[1:]]
        for index, snap in enumerate((entry, after)):
            data = scores[index::2]
            assert sha(struct.pack(f"<{len(data)}i", *data)) == snap["digest"]
        return dict(
            observations=sha(base), start=entry["pin"], after=after, actions=len(data)
        ), r.cost


def run(h):
    branch = read(dest / f"fork-{h}.gz")
    i = branch["parents"][0]
    cut = branch["branches"][str(i)][-1][1]["terms"]
    items = dict(on=source(h)["hist"][-1]["terms"], fixed=cut, own=cut)
    checks = (home / f"{36 + h}-check.txt").read_bytes().splitlines()
    work = []
    rounds = []
    for j in range(4):
        t = cpu()
        traces = collect(h, j, items)
        elapsed = cpu() - t
        cost = {"teacher": elapsed}
        records = {}
        private = checks[j::4][:120]
        assert len(private) == 120
        for m in list(items):
            stream = [g[2 if m == "own" else 1] for g in traces]
            records[m], cost[m] = lesson(h, j, items[m], stream, private)
            items[m] = records[m]["after"]["terms"]
        assert records["on"]["observations"] == records["fixed"]["observations"]
        rounds.append(dict(traces=traces, fits=records))
        cost["total"] = cpu() - t
        work.append(cost)
    put(dest / f"develop-{h}.gz", rounds)
    put(lab / f"lesson-{h}.json", work)
    print("developed", h, flush=True)


if __name__ == "__main__":
    for h in range(12):
        if not (lab / f"lesson-{h}.json").exists():
            run(h)
    if not (dest / "develop-cpu.gz").exists():
        put(
            dest / "develop-cpu.gz", [read(lab / f"lesson-{h}.json") for h in range(12)]
        )

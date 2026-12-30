"""Action-level and game-level changes after interventions on graph depth."""

from shared_v import res, store, table, work, interval
from fast import export, call
from larger import starts
from matches import state, replay, check
from train import call as graph, pack, rows
import json
import gzip
import sys
import numpy as np

layout = (
    [(3, "full"), (8, "none")]
    + [(30 + i, f"prefix{i}") for i in range(1, 8)]
    + [(40 + i, f"skip{300 + i}") for i in range(8)]
)


def setup(k):
    rules = json.loads((res / f"learning-{k}.json").read_text())["review"]
    export(k, {key: rules for _, key in layout}, "omit", layout)


def verify(k):
    lines = rows(k)[::47]
    xy = [tuple(map(int, line.split()[2:4])) for line in lines]
    m = sum((len(line.split()) - 4) // 2 for line in lines)
    data = np.concatenate(
        [
            np.array(list(map(int, z.split())), dtype=object).reshape(len(layout), -1)[
                :, 1:
            ]
            for z in call(k, "details", xy, "omit")
        ],
        axis=1,
    ).astype(int)
    src = work / "observed"
    dst = work / "omitted"
    src.write_bytes(pack(k, lines))
    for j, (typ, _) in enumerate(layout):
        if typ < 40:
            continue
        graph(
            "use-test",
            work / f"learning-{k}.sqlite",
            "review",
            src,
            dst,
            f"omit-{typ + 260}",
        )
        assert np.array_equal(np.fromfile(dst, "<i4", m), data[j])
    return m * 8


def games(k):
    paths = starts()[512 * (k // 3) : 512 * (1 + k // 3)]
    root = []
    scores = []
    changes = []
    for j in range(16):
        f = f"knockout-{k}-{j}.gz"
        queries = []
        seqs = []
        for i, line in enumerate(gzip.open(res / f"later-{k}-{j}.gz", "rt")):
            t = i + 64 * j
            xy = state(replay(8, paths[t // 2])[0], 1)
            queries.append((*xy, t % 2, 790200 + k // 3 * 1024 + t, 100))
            seqs.append(line.split()[2])
        if not (res / f).exists():
            assert "play" in sys.argv
            batch = call(k, "match", queries, "omit")
            store(f, gzip.compress(("\n".join(batch) + "\n").encode(), mtime=0))
        for i, line in enumerate(gzip.open(res / f, "rt")):
            t = i + 64 * j
            z = {
                s: check(paths[t // 2].hex() + s, t % 2, None) / 2
                for s in set(line.split())
            }
            assert line.split()[0] == seqs[i]
            scores.append([z[s] for s in line.split()])
            changes.append([int(s != seqs[i]) for s in line.split()])
            root.append([int(s[:2] != seqs[i][:2]) for s in line.split()])
    return (
        np.array(scores).reshape(-1, 2, len(layout)).mean(1),
        np.sum(changes, axis=0),
        np.sum(root, axis=0),
    )


if __name__ == "__main__":
    out = []
    for cohort in range(2):
        data = []
        diff = []
        first = []
        checked = 0
        for k in range(3 * cohort, 3 * cohort + 3):
            setup(k)
            checked += verify(k)
            s, d, r = games(k)
            data.append(s)
            diff.append(d)
            first.append(r)
            print(k, checked, flush=True)
        a = np.mean(data, axis=0)
        for j, (_, name) in enumerate(layout):
            for ref in [0, 1, 2, 3]:
                out.append(
                    [
                        cohort,
                        name,
                        layout[ref][1],
                        len(a),
                        checked,
                        sum(x[j] for x in first),
                        sum(x[j] for x in diff),
                        *interval(a[:, j]),
                        *interval(a[:, j] - a[:, ref]),
                    ]
                )
    table(
        "interventions.csv",
        "cohort arm ref openings native_score_checks first_action_changes paths_changed score low high delta lower upper",
        out,
    )

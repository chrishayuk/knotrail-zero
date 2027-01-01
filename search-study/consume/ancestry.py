"""Trace actual use and test individual consumer knockouts after freezing."""

from evolution import build, input_rows
from fast import export
from train import call, pack
from shared_v import work, res, table, store, load
from pathlib import Path
import tempfile
import subprocess
import copy
import gzip
import json
import numpy as np


def intervene(k, model):
    data = {"full": model}
    chains = {0: []}
    persistence = {0: False}
    for j, (label, a, b, g, parent, _) in enumerate(model):
        chains[label] = chains[parent] + [label]
        persistence[label] = persistence[parent] or a % 6 >= 4 or b % 6 >= 4
        if g >= 0:
            knockout = copy.deepcopy(model)
            knockout[j][1:3] = [0, 1]
            data[label] = knockout
    export(k, data, "pieces", [(5, t) for t in data])
    return list(data), chains, persistence


def play(xy, k, tag):
    payload = "".join(f"{a} {b}\n" for a, b in xy)
    data = subprocess.check_output(
        [work / "player/verify", str(k), "pieces"], input=payload.encode()
    )
    store(f"contribution-{tag}-{k}.gz", gzip.compress(data, mtime=0))
    return data.decode().splitlines()


def traces(k, tag, n, activity, effects, examples):
    model = json.loads((res / f"learning-{k}.json").read_text())["promote"]
    keys, chains, uses = intervene(k, model)
    xy, truth = zip(*input_rows(tag, n))
    steps = play(xy, k, tag)
    lead = load(res / f"votes-{tag}-{k}.gz")["promote"]
    paths = [s.split()[0] for s in gzip.open(res / f"solved-{tag}.gz", "rt")][:n]
    moves = [sorted(t) for t in truth]
    count = sum(map(len, moves))
    # The input carries all legal actions and no teacher or oracle counts.
    rows = [
        (
            "0 0 " + str(a) + " " + str(b) + " " + " ".join(f"{m} 0" for m in actions)
        ).encode()
        for (a, b), actions in zip(xy, moves)
    ]
    byarm = np.zeros((len(keys), n, 3), int)
    for i, (line, ref) in enumerate(zip(steps, truth, strict=True)):
        oracle, raw = line.split("|")
        z = list(map(int, oracle.split()))
        assert dict(zip(z[::2], z[1::2])) == ref
        for j, (a, w) in enumerate(
            np.array(list(map(int, raw.split()))).reshape(-1, 2)
        ):
            byarm[j, i] = [a, ref[a], w]
        assert byarm[0, i, 0] == bytes.fromhex(lead)[i]
    with tempfile.TemporaryDirectory(dir=work) as d:
        src = Path(d) / "play"
        dst = Path(d) / "decision"
        src.write_bytes(pack(k, rows))

        def probe(key):
            call(
                "use-test",
                work / f"learning-{k}.sqlite",
                "promote",
                src,
                dst,
                "trace" if key == "full" else f"mute-{key}",
            )
            return np.fromfile(dst, "<i4", count)

        scores = probe("full")
        all_data = dst.read_bytes()
        traces = np.frombuffer(all_data, "u1", offset=4 * count + 24 * n).reshape(
            len(model), count
        )
        indices = np.cumsum([0] + list(map(len, moves)))
        main = byarm[0]
        for i, term in enumerate(model):
            node = term[0]
            active = traces[i] > 0
            varies = np.maximum.reduceat(
                traces[i], indices[:-1]
            ) != np.minimum.reduceat(traces[i], indices[:-1])
            activity.append(
                [
                    k,
                    tag,
                    node,
                    *term[1:],
                    len(chains[node]),
                    int(uses[node]),
                    count,
                    int(active.sum()),
                    int(np.logical_or.reduceat(active, indices[:-1]).sum()),
                    int(varies.sum()),
                ]
            )
        for j, node in enumerate(keys):
            arm = byarm[j]
            mask = scores if not j else probe(node)
            assert np.array_equal(
                np.array(
                    [
                        v[mask[indices[i] : indices[i + 1]].argmax()]
                        for i, v in enumerate(moves)
                    ]
                ),
                arm[:, 0],
            )
            if not j:
                continue
            delta = main[:, 0] != arm[:, 0]
            gained = (main[:, 2] > 0) & (arm[:, 2] <= 0)
            lost = (arm[:, 2] > 0) & (main[:, 2] <= 0)
            better = main[:, 1] > arm[:, 1]
            worse = main[:, 1] < arm[:, 1]
            effects.append(
                [
                    k,
                    tag,
                    node,
                    len(chains[node]),
                    int(uses[node]),
                    n,
                    int(delta.sum()),
                    int(better.sum()),
                    int(worse.sum()),
                    int(gained.sum()),
                    int(lost.sum()),
                ]
            )
            if not uses[node]:
                continue
            for verdict, which in [("help", gained & better), ("harm", lost & worse)]:
                for i in np.flatnonzero(which)[:1]:
                    sl = slice(indices[i], indices[i + 1])
                    examples.append(
                        dict(
                            direction=verdict,
                            k=k,
                            family=tag,
                            root=int(i),
                            path=paths[i],
                            node=node,
                            seq=chains[node],
                            chain=[
                                dict(term=row, activation=traces[t, sl].tolist())
                                for t, row in enumerate(model)
                                if row[0] in chains[node]
                            ],
                            legal=moves[i],
                            full=main[i].tolist(),
                            intervention=arm[i].tolist(),
                            scores=scores[sl].tolist(),
                            off=mask[sl].tolist(),
                            values=truth[i],
                        )
                    )
    print("contributions", k, tag, len(keys) - 1, len(examples), flush=True)


if __name__ == "__main__":
    build()
    activity = []
    effects = []
    examples = []
    for k in range(6):
        for panel, n in [("random", 1024), ("shift", 512)]:
            traces(k, panel, n, activity, effects, examples)
    table(
        "active.csv",
        "stream panel node left right gate parent weight depth reads_persistence legal active boards varies",
        activity,
    )
    table(
        "contribution.csv",
        "stream panel node depth reads_persistence boards choice_changes improved damaged guarantees_added lost",
        effects,
    )
    store("examples.json", json.dumps(examples, sort_keys=True, indent=1) + "\n")

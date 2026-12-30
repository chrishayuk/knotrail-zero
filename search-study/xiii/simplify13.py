"""Exploratory only. Apply the pre-existing controls throughout a game."""

import json
from learn13 import out, previous, work, read, put, call, line, cpu, receipt, pairs
from xii import inputs
from results13 import ci


def remap(t):
    if "col" not in t:
        return t
    return dict(t, col=t["col"] + 22, left=remap(t["left"]), right=remap(t["right"]))


def main():
    start = cpu()
    data = read(out / "c-2-input.gz")
    reference = read(out / "c-2-out.gz")
    models = read(out / "c-controls.gz")
    original = read(out / "c-learn.gz")["models"]
    frozen = (out / "c-models.txt").read_text().splitlines()
    result = {}

    def evaluate(names, idx, roots, games):
        for key, j in zip(names, idx, strict=True):
            w = [r[j + 1][2] for r in roots]
            d = [
                int(v) - int(r[1][2])
                for r, v in zip(reference["roots"]["proof"], w, strict=True)
            ]
            delta = [
                100 * (int(v) - int(r[8][2]))
                for r, v in zip(reference["roots"]["proof"], w, strict=True)
            ]
            paired = [row[j] for row in games]
            vs = [
                25 * (v - r[7]) for r, v in zip(reference["games"], paired, strict=True)
            ]
            result[key] = dict(
                added=[k for k, v in enumerate(d) if v == 1],
                lost=[k for k, v in enumerate(d) if v == -1],
                net=ci([100 * v for v in d]),
                score=ci([25 * v for v in paired]),
                score_minus_expanded=ci(vs),
                net_minus_expanded=ci(delta),
                pairs=paired,
            )
            print(
                key,
                d.count(1),
                d.count(-1),
                result[key]["score"],
                ci(vs),
                ci(delta),
                flush=True,
            )

    for mode, keys in enumerate(
        [["ranks", "local", "stump"], ["rep0", "rep1", "rep2"]]
    ):
        cfg = work / "other.txt"
        rows = frozen[:5]
        for j, key in enumerate(keys):
            for m in models:
                trees = original[j]["expanded"] if mode else m[key]
                rows.append(
                    line([remap(t) for t in trees] if key == "local" else trees)
                )
        cfg.write_text("\n".join(rows + frozen[14:]) + "\n")
        roots = call("c", "proof", cfg, data["roots"])
        games = call("c", "play", cfg, data["games"])
        for group, stored in [
            (roots, reference["roots"]["proof"]),
            (games, reference["games"]),
        ]:
            assert [r[:5] for r in group] == [r[:5] for r in stored]
        if not mode:
            cases = call("c", "inspect", cfg, data["challenge"])
            from learn13 import predict
            from statistics import mean

            for f, _, values, *_ in cases:
                for j, key in enumerate(keys):
                    x = f[22:] if key == "local" else f
                    assert (
                        abs(mean(predict(m[key], x) for m in models) - values[5 + j])
                        < 1e-12
                    )
        evaluate(keys, [5, 6, 7], roots, games)

    def old(cmd, kind):
        return [
            json.loads(r)
            for r in inputs(
                "c", 11, cmd, previous / "c-models9.txt", body=pairs(data[kind])
            )
        ]

    evaluate(
        ["XII-binary", "XII-continuous", "XII-competition", "XII-consequence"],
        range(5, 9),
        old("proof", "roots"),
        old("play", "games"),
    )
    put(out / "exploratory.gz", result)
    receipt("exploratory", cpu() - start)


if __name__ == "__main__":
    main()

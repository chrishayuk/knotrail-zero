"""Observe self-application on additional random trajectories. No solver calls."""

import json
import random
from util import programs, save, table, out
from mine import initial, capture, codebook, layers
from assess import levels, infer, batch
from transfer import bit


def validation(k):
    rng = random.Random(674511 + k)
    # A uniform legal game played all the way to termination.
    for _ in range(512):
        b = initial(8)
        side = 1
        changed = set()
        passes = 0
        snap = None
        for t in range(121):
            if t == 52:
                snap = b.copy()
            moves = [p for p in range(64) if capture(b, 8, p, side)]
            if moves:
                a = rng.choice(moves)
                inv = capture(b, 8, a, side)
                if snap:
                    changed.update(inv)
                b.update(dict.fromkeys(inv + [a], side))
                passes = 0
            else:
                passes += 1
                if passes == 2:
                    break
            side = -side
        if snap:
            yield snap, bit(changed)


def choose():
    rows = []
    selected = {}
    for k, model in enumerate(levels()):
        book = codebook(programs[k])
        totals = {}
        for b, changed in validation(k):
            for arm, known in layers(b, book).items():
                series = infer(b, known, model["2048"][arm], arm != "plain")
                for cap in [1, 2, 3, 4, 5, 64]:
                    m = series[min(cap, len(series) - 1)]
                    hit = totals.setdefault((arm, cap), [0, 0, 0])
                    hit[0] += 1
                    hit[1] += m.bit_count()
                    hit[2] += (m & changed).bit_count()
        selected[k] = {}
        for (arm, cap), row in totals.items():
            rows.append([k, arm, cap, *row])
            if not row[2] and row[1] > selected[k].get(arm, [0])[0]:
                selected[k][arm] = [row[1], cap]
    table("schedule.csv", "model arm cap games hits changes", rows)
    save("picked.json", json.dumps(selected, indent=1) + "\n")
    print(selected, flush=True)


def costs():
    models = levels()
    rows = []
    for i, model in enumerate(models):
        for n, pool in model.items():
            for arm, patterns in pool.items():
                target = model["2048"][arm]
                rows.append(
                    [
                        i,
                        arm,
                        n,
                        len(patterns),
                        sum(v.bit_count() for row in patterns for v in row[2:]),
                        int(patterns == target),
                    ]
                )
    table(
        "costs.csv",
        "model arm games directions accepted_categories exact_full_table",
        rows,
    )


def test():
    # This independent post-hoc phase reads previously frozen choices.
    models = levels()
    selected = json.loads((out / "picked.json").read_text())
    rows = []
    tests = list(batch("fresh"))
    for i, p in enumerate(programs):
        model = models[i]["2048"]
        book = codebook(p)
        for mode in ["sites", "links", "empty_start"]:
            key = "sites" if mode == "sites" else "links"
            cap = 64 if mode == "empty_start" else selected[str(i)][key][1]
            counts = [0] * 6
            for b, _, bad, _, _ in tests:
                init = layers(b, book)
                seq = infer(b, init.get(mode, 0), model[key])
                m = seq[min(cap, len(seq) - 1)]
                counts[0] += m.bit_count()
                counts[1] += (m & bad).bit_count()
                counts[2] += (init["links"] & ~m).bit_count()
                counts[3] += min(cap, len(seq) - 1)
                counts[4] = max(counts[4], min(cap, len(seq) - 1))
                counts[5] += m != infer(b, init["links"], model["links"])[-1]
            rows.append([i, mode, cap, *counts])
    table(
        "selected.csv",
        "model arm cap hits errors lost steps max_depth unequal_to_full",
        rows,
    )


if __name__ == "__main__":
    choose()
    costs()
    test()

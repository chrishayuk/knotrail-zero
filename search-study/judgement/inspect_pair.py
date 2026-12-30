"""Retrospective identification only. None of this file is imported by fitting."""

from journal import table, use
from score import atoms, order, names, contexts, fitted, Batch
from fit_judgement import dataset, residual, screen
from rounds import state
from convert import apply
from games import replay
from transfer import coords, bit
import json


def identity(i):
    return atoms[order[i]] if i < len(atoms) else ("-", "unit", "-")


pair = sorted(
    i for i in range(len(atoms)) if identity(i) in [(1, "base", 22), (1, "base", 23)]
)
assert len(pair) == 2


def witness():
    sample = json.loads((use / "results/swings.json").read_text())["better"]
    b, s = replay(8, [-1 if a == 64 else a for a in bytes.fromhex(sample["prefix"])])
    b = {i: c * s for i, c in b.items()}
    return b, apply(apply(b, 1, 48), -1, 49)


def main():
    b, next_b = witness()
    rules = []
    local = []
    support = []
    for k in range(3):
        test = Batch(k, [state(b, 1), state(next_b, 1)])
        first, second = test.slices()
        assert test.moves[second].tolist() == [56, 57]
        assert test.flags[second][:, pair].tolist() == [[1, 1], [0, 0]]
        batch, y, ids = dataset(k)
        x = batch.flags[:, pair]
        both = x.all(axis=1)
        delta = residual(batch, y, batch.base)
        for i, c in enumerate(batch.context.T):
            on = both & (c != 0)
            support.append(
                [
                    k,
                    contexts[i],
                    int(on.sum()),
                    len(set(ids[batch.group[on]])),
                    round(float(delta[on] @ c[on]), 5),
                ]
            )
        selected = list(screen(batch, delta))
        for arm, (bank, weights) in enumerate(fitted(k)):
            for (a, d, j), w in zip(bank, weights, strict=True):
                rules.append(
                    [
                        k,
                        names[1 + arm],
                        *identity(a),
                        *identity(d),
                        contexts[j],
                        w,
                        int([a, d] == pair),
                    ]
                )
        for arm, z in enumerate([test.z[:, 0], *test.predictions(k)]):

            def move(part):
                return "+".join(
                    coords(bit(test.moves[part][z[part] == z[part].max()].tolist()), 8)
                )

            def found(bank):
                return sum([a, d] == pair for a, d, j in bank)

            local.append(
                [
                    k,
                    (["USE"] + names)[arm],
                    move(first),
                    move(second),
                    float(z[second][0] - z[second][1]),
                    found(selected[arm - 2]) if arm >= 2 else "-",
                    found(fitted(k)[arm - 2][0]) if arm >= 2 else "-",
                ]
            )
    table(
        "rulebook.csv",
        "history arm src group idx other family index gate weight pair",
        rules,
    )
    table("pair_support.csv", "history condition firings games residual", support)
    table(
        "witness.csv",
        "history arm first after_reply A8_minus_B8 shortlisted joint_rules",
        local,
    )


if __name__ == "__main__":
    main()

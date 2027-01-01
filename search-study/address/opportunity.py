"""After the freeze, distinguish limited representation from failed rule selection."""

from logbook import out, table
from acquire import proposals
from diagnostic import population, partitions
from fetch import Address, evaluate, names, programs, WIDTH
import csv
import sys
import numpy as np


def opportunity(panel):
    tag = panel + "-families"
    states, ids, labels = population(tag)
    rows = list(csv.DictReader((out / f"{tag}-conflicts.csv").open()))
    codes = [int(row["group"]) for row in rows]
    which = [int(row["row"]) for row in rows]
    panel_rows = []
    if which:
        b = Address(0, [states[i] for i in which])
        good = [
            np.array(list(labels[i].values())) == max(labels[i].values()) for i in which
        ]
        assert all(b.sizes == 2)

        def errors(x):
            keys = [(c, v.tobytes()) for c, v in zip(codes, x, strict=True)]
            return sum(n for _, n in partitions(keys, good)[1])

        def measure(x):
            return errors(x), errors(x[:, 0].astype(np.int16) - x[:, 1])

        for k in range(3):
            bank = proposals(k)
            chosen = programs(k)[0]
            for op, name in enumerate(names[1:7]):
                bank[:, 0] = op
                x = evaluate(b.data, bank).reshape(len(rows), 2, -1)
                actual = evaluate(b.data, chosen[op]).reshape(len(rows), 2, WIDTH)
                # Contiguous blocks match the gate/probe sampling and each cover all 24 buckets.
                ref = [
                    measure(x[:, :, j : j + WIDTH]) for j in range(0, len(bank), WIDTH)
                ]
                mean = np.mean(ref, axis=0)
                panel_rows.append(
                    [
                        k,
                        name,
                        errors(np.zeros(len(rows))),
                        *measure(x),
                        *mean,
                        *measure(actual),
                    ]
                )
    table(
        f"{tag}-opportunity.csv",
        "history arm before full full_margin random_mean random_margin_mean selected selected_margin",
        panel_rows,
    )


if __name__ == "__main__":
    opportunity(sys.argv[1])

"""Retrospective target intervention with the same privileged state sample."""

from pathlib import Path
import sys

from privileged_data import split, save
from represent2_depth import lab, root
from represent2_fit import trial
from represent2_scores import table
from represent2_self import mirror, ledger
from represent_models import check

names = ("top", "corrected")


def translate(s, mask, raw):
    legal = [c for c in range(7) if s.count(str(c)) < 6]
    assert legal == [c for c, y in enumerate(mask) if y != "X"]
    n = len(legal)
    choice = int(raw[3 + n])
    visits = dict(zip(legal, map(int, raw[4 + n : 4 + 2 * n]), strict=True))
    assert sum(visits.values()) == 511 and visits[choice] == max(visits.values())
    ok = [c for c in legal if mask[c] == "1"]
    corrected = choice if choice in ok else max(ok, key=visits.get)
    return tuple(
        "".join("X" if v == "X" else str(int(j == c)) for j, v in enumerate(mask))
        for c in (choice, corrected)
    )


def fit():
    check(root / "players.sha256")
    train, _ = split()
    labels = dict(
        r.split() for r in Path("work/privileged/fit.txt").read_text().splitlines()
    )
    previous = (lab / "examples.txt").read_text().splitlines()
    outputs = {name: [] for name in names}
    j = mistakes = multiple = 0
    for _, _, line in train:
        row = line.split()
        i, s = row[:2]
        y = labels[s]
        if len(set(y) - {"X"}) == 1:
            continue
        best = max(y, key="XLDW".index)
        mask = "".join("X" if v == "X" else str(int(v == best)) for v in y)
        assert previous[j : j + 2] == [
            f"{i} {s} {mask}",
            f"{i} {s.translate(mirror)} {mask[::-1]}",
        ]
        new = translate(s, mask, row)
        for name, m in zip(names, new, strict=True):
            outputs[name].extend(
                [f"{i} {s} {m}\n", f"{i} {s.translate(mirror)} {m[::-1]}\n"]
            )
        j += 2
        mistakes += new[0] != new[1]
        multiple += mask.count("1") > 1
    assert j == len(previous) == 71382
    table(
        "label-counts",
        "decisions wrong_top tied_optima",
        [[j // 2, mistakes, multiple]],
    )
    files = []
    for k, stream in outputs.items():
        base = "label-" + k
        p = lab / (base + ".txt")
        save(p, "".join(stream))
        args = (lab / "mixed.cmd").read_text().splitlines()[0].split()
        args[2] = str(p)
        args[-1] = str(lab / (base + ".diag"))
        if not Path(args[-1]).exists():
            trial(base, args)
        files.extend(
            [p, Path(args[-1]), Path(args[-1] + ".initial"), lab / (base + ".cmd")]
        )
    ledger("labels", [root / "labels.md", root / "players.sha256", *files])


if __name__ == "__main__":
    if sys.argv[1] == "fit":
        fit()

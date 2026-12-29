"""Paired transitions in capabilities, separating initial choice from continuation."""

from collections import defaultdict
from itertools import chain
import numpy as np
from represent2_report import grouped, source
from represent2_freeze import original
from represent2_scores import table
from represent2_depth import root, lab
from represent_models import check


def run():
    check(root / "players.sha256")
    records = defaultdict(dict)
    for r in (root / "proofs.txt").read_text().splitlines():
        name, s, flag, *_ = r.split()
        records[name][s] = int(flag == "W")
    sample = [r.split() for r in (lab / "outcomes.txt").read_text().splitlines()]
    idx = {s: j for j, (s, v) in enumerate(sample)}
    roots = list(records["primary"])
    subset = np.array([idx[s] for s in roots])
    cluster = np.array([int(x[0]) for x in source()])[subset]
    offset = (
        len((lab.parent / "privileged/holdout.txt").read_text().splitlines()) + 6705
    )
    choices = {
        a: np.array(list(map(int, b[offset : offset + len(sample)])), int)[subset]
        for a, b in (
            r.split() for r in (root / "decisions.txt").read_text().splitlines()
        )
    }
    y = np.array([list(sample[i][1]) for i in subset])
    live = {a: y[np.arange(len(y)), b] == "W" for a, b in choices.items()}
    win = {a: np.array([z[s] for s in roots], int) for a, z in records.items()}
    assert all((m <= live[a]).all() for a, m in win.items())
    old = np.logical_or.reduce([win[k] for k in original])
    allrows = []
    pairs = []
    for a, b in chain(
        [
            (k, "primary")
            for k in (
                "frozen-direct",
                "refit-local",
                "exact-576-pool",
                "matched-0",
                "ungated",
                "runner",
                "net-reflection",
                "ARENA",
            )
        ],
        [
            ("runner-plain", "runner"),
            ("mixed", "rule"),
            ("raw", "spread"),
            ("rule", "primary"),
        ],
        [(k, k.replace("own-match", "self")) for k in win if k.startswith("own-match")],
        [("primary", "repeat-1"), ("primary", "repeat-2")],
        [("matched-1", "repeat-1"), ("matched-2", "repeat-2")],
    ):
        diff = win[b] - win[a]
        for u, v, ev in [(a, b, "forward"), (b, a, "reverse")]:
            gain = win[v] > win[u]
            same = choices[u] == choices[v]
            n = gain.sum()
            row = [
                u,
                v,
                ev,
                win[u].sum(),
                win[v].sum(),
                int((win[v] & win[u]).sum()),
                int((win[v] < win[u]).sum()),
                n,
                int((gain & same).sum()),
                int((gain & ~same & live[u]).sum()),
                int((gain & ~live[u]).sum()),
                int((gain & ~old).sum()),
                *grouped(win[v] - win[u], np.ones(len(y), bool), cluster),
            ]
            assert sum(row[8:11]) == n
            allrows.append(row)
        for j in np.flatnonzero(diff):
            pairs.append(
                [
                    a,
                    b,
                    roots[j],
                    cluster[j],
                    choices[a][j],
                    choices[b][j],
                    int(live[a][j]),
                    int(live[b][j]),
                    win[a][j],
                    win[b][j],
                ]
            )
    table(
        "coexist",
        "before after direction base total retained lost gained same_action changed_win changed_inferior gains_absent_inventory delta low high",
        allrows,
    )
    table(
        "witnesses",
        "before after root cluster move1 move2 viable1 viable2 guaranteed1 guaranteed2",
        pairs,
    )
    table(
        "composition",
        "a b union both primary_outside both_lost_by_primary",
        [
            [
                a,
                b,
                int((win[a] | win[b]).sum()),
                int((win[a] & win[b]).sum()),
                int(((win[a] | win[b]) < win["primary"]).sum()),
                int(((win[a] & win[b]) > win["primary"]).sum()),
            ]
            for a, b in [
                ("ungated", "matched-0"),
                ("refit-local", "frozen-direct"),
                ("self-307051", "self-307052"),
                ("repeat-1", "repeat-2"),
            ]
        ],
    )
    for name in [
        "primary",
        "runner",
        "rule",
        "spread",
        "refit-local",
        "net-reflection",
        "ARENA",
        "self-307051",
        "self-307052",
    ]:
        print(name, int(win[name].sum()), int(live[name].sum()), len(y), flush=True)
    table(
        "conversion",
        "name roots winning_first completed failures_after_first pct_given_winning_first",
        [
            [
                k,
                len(y),
                live[k].sum(),
                m.sum(),
                live[k].sum() - m.sum(),
                100 * m.sum() / live[k].sum(),
            ]
            for k, m in win.items()
        ],
    )


if __name__ == "__main__":
    run()

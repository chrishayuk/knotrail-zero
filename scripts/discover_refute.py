"""Only after breadth-first verification, look for cheaper witnesses on unresolved roots.

Every opponent move is legal. No outcomes or records are fed to a learner.
"""

import csv
from random import Random
from discover import root, run, write
from discover_witness import board, wins
from discover_exam import frozen
from represent2_integrity import terminal


def main():
    spec = frozen()
    pool = [
        r
        for r in csv.DictReader((root / "counterfactual.csv").open())
        if r["old"] == "?"
    ]
    pending = {r["root"]: r for r in pool}
    rng = Random(308006)
    rows = []
    for attempt in range(9):
        # Play the new policy on defence. Later attempts vary the replies.
        states = {k: k for k in pending}
        for turn in range(42):
            if not states:
                break
            moves = run(
                "discover_chain",
                ["play", *spec["full" if turn % 2 else "filter"]],
                states.values(),
            )
            for (orig, s), x in zip(list(states.items()), moves, strict=True):
                a, b, legal = board(s)
                if turn % 2 and attempt and rng.randrange(10) < attempt:
                    x = rng.choice(list(legal))
                assert x in legal
                t = s + x
                if not wins(a | legal[x]) and len(t) < 42:
                    states[orig] = t
                    continue
                del states[orig]
                if terminal(t) != len(orig) % 2:
                    assert t[len(orig)] == pending[orig]["before"]
                    rows.append([orig, attempt, t[len(orig) :]])
                    del pending[orig]
        assert not states
        print(attempt, "unresolved", len(pending), flush=True)
    rows.extend([orig, "?", "-"] for orig in pending)
    write("refutations", "root attempt path", rows)


if __name__ == "__main__":
    main()

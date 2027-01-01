"""Reopen earlier programmes, vary their use in teaching, and leave deployment fixed."""

from game import *
from acquire import investigate, trial, reopen, use, tempfile
from model import decision


def train(h, d):
    old = read(out / f"history{h}.gz")
    prefix = reopen(d / "old", old["records"][:2])
    assert prefix["pin"] == old["stages"][1]["pin"]
    parents = [use(r, r["scope"], "promote")["trial"]["spec"] for r in prefix["rows"]]
    saved = read(out / f"tapes{h}-2.gz")
    paths = read(out / f"roots{h}.gz")[2]
    states = [replay(bytes.fromhex(p)) for p in paths]
    seed = 928100000 + 10000 * h + 4000
    rows = []
    for mask in range(4):
        subset = [p if mask >> j & 1 else None for j, p in enumerate(parents)]
        tape = [investigate(s, subset, seed + i) for i, s in enumerate(states)]
        changes = sum(
            a[1] != b[1]
            for group, base in zip(tape, saved["without"])
            for acts, refs in zip(group, base)
            for a, b in zip(acts, refs)
        )
        t = trial(states, tape, "main", seed)
        if mask in [0, 3]:
            assert tape == saved["withParent" if mask else "without"]
            assert t == old["stages"][2]["main" if mask else "scratch"]
        else:
            save(out / f"counter{h}-{mask}.gz", tape)
        rows.append(dict(mask=mask, changedLabels=changes, trial=t, hash=digest(tape)))
    save(out / f"branches{h}.gz", rows)
    print(h, [r["changedLabels"] for r in rows], flush=True)


def assess(h):
    refs = read(out / "refits.gz")[h - 6]
    tests = read(out / f"branches{h}.gz")
    starts = [p for row in read(out / "confirm.json") for p in row["ends"]]
    results = []
    for x in starts:
        root = replay(bytes.fromhex(x))
        runs = []
        for entry in tests:
            t = entry["trial"]
            policy = refs["main"][:2] + [t["spec"] if t["accepted"] else None]
            seq = []

            def visit(s, own):
                ms = moves(s)
                if not ms:
                    return (1 if own else -1) * diff(s) > 0
                if not own:
                    return all(visit(play(s, a), True) for a in ms)
                m = decision(s, policy) if len(ms) > 1 else ms[0]
                seq.append(m)
                return visit(play(s, m), False)

            verdict = visit(root, True)
            runs.append([bytes(seq).hex(), int(verdict)])
        results.append(runs)
    save(out / f"contrasts{h}.gz", results)


if __name__ == "__main__":
    for h in range(6, 12):
        with tempfile.TemporaryDirectory(dir=tmp) as d:
            train(h, Path(d))
    for h in range(6, 12):
        assess(h)

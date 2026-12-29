"""Post-match causal audit on all changed decisions. No feedback to fitting."""

from collections import Counter
from pathlib import Path

from discover import root, run, save, write, winning
from discover_exam import frozen, holdout
from represent2_self import key

lines = winning(7, 6, 4)


def board(s):
    cols = [0] * 7
    pieces = [0, 0]
    for i, j in enumerate(map(int, s)):
        assert cols[j] < 6
        pieces[i % 2] |= 1 << (j + 8 * cols[j])
        cols[j] += 1
    return (
        pieces[len(s) % 2],
        pieces[1 - len(s) % 2],
        {str(c): 1 << (8 * h + c) for c, h in enumerate(cols) if h < 6},
    )


def wins(mask):
    return any(mask & m == m for m in lines)


def options(s, c):
    own, other, legal = board(s)
    q = legal[c]
    union = {}
    for m in lines:
        if not m & q or m & other or (m & own).bit_count() != 2:
            continue
        for x, p in legal.items():
            if x != c and p & m:
                union.setdefault(x, []).append(f"{m:x}")
    return union


def prove(roots, spec, cap):
    # Branch over every legal reply. A resource limit yields unknown, never a loss.
    active = {s: [s] for s in roots}
    result = {}
    used = Counter()
    while active:
        batch = [t for path in active.values() for t in path]
        moves = iter(run("discover_chain", ["play", *spec], batch))
        nxt = {}
        for s, positions in active.items():
            children = set()
            counter = None
            for t in positions:
                c = next(moves)
                if counter is not None:
                    continue
                used[s] += 1
                a, b, legal = board(t)
                if wins(a | legal[c]):
                    continue
                if len(t) == 41:
                    counter = t + c
                    continue
                for d, p in board(t + c)[2].items():
                    if wins(b | p) or len(t) == 40:
                        counter = t + c + d
                        break
                    children.add(t + c + d)
            if counter is not None:
                result[s] = ("F", counter[len(s) :], used[s])
            elif not children:
                result[s] = ("W", "-", used[s])
            elif used[s] + len(children) > cap:
                result[s] = ("?", "-", used[s])
            else:
                nxt[s] = sorted(children)
        active = nxt
    return result


def main():
    specs = frozen()
    choices = {
        (p, n): d
        for p, n, d in map(str.split, (root / "choices.txt").read_text().splitlines())
    }
    positions = holdout()
    prior = {
        key(s.split()[-1])
        for s in Path("work/represent2/coverage/full.sources").read_text().splitlines()
    }
    prior.update(
        key(s[:n])
        for s in Path("work/represent2/renewal/307120.games").read_text().splitlines()
        for n in range(6, len(s) + 1)
    )
    records = []
    changed = []
    duplicate = None
    decisions = {}
    for (s, mask), c, d in zip(
        positions, choices["holdout", "filter"], choices["holdout", "full"], strict=True
    ):
        if c != d:
            changes = options(s, d)
            assert len(changes) >= 2
            changed.append(s)
            decisions[s] = (mask, c, d, "/".join(sorted(changes)))
        if duplicate is None and "0" in mask:
            for j, v in enumerate(mask):
                if v != "0":
                    continue
                m = options(s, str(j))
                if len(m) == 1 and sum(map(len, m.values())) >= 2:
                    a, b, legal = board(s)
                    if not any(
                        wins(w | p) for p in legal.values() for w in [a, b]
                    ) and not any(wins(b | p) for p in board(s + str(j))[2].values()):
                        duplicate = (s, str(j), mask, m)
                        break
    before = prove(changed, specs["filter"], 2048)
    after = prove(changed, specs["full"], 2048)
    for s in changed:
        mask, c, d, ends = decisions[s]
        records.append(
            [s, len(s), int(key(s) in prior), mask, c, d, ends, *before[s], *after[s]]
        )
    write(
        "counterfactual",
        "root ply prior mask before after endpoints old old_reply old_calls new new_reply new_calls",
        records,
    )
    print("New behaviour", Counter((before[s][0], after[s][0]) for s in changed))
    print(
        "Transpositions",
        sum(key(s) in prior for s in changed),
        "of",
        sum(key(s) in prior for s, _ in positions),
    )
    print("Duplicate", duplicate)
    found = [
        s
        for s in changed
        if before[s][0] == "F"
        and after[s][0] == "W"
        and key(s) not in prior
        and 12 <= len(s) < 26
    ]
    if found:
        s = min(found, key=lambda k: (len(before[k][1]), len(k), k))
        mask, c, d, ends = decisions[s]
        replies = board(s + d)[2]
        moves = run(
            "discover_chain", ["play", *specs["full"]], [s + d + x for x in replies]
        )
        text = f"position {s}\nold {before[s][1]}\nnew {d}\nendpoints {ends}\n"
        for x, y in zip(replies, moves, strict=True):
            a, b, legal = board(s + d + x)
            assert not wins(b) and wins(a | legal[y])
            text += f"defence {x} response {y}\n"
        if duplicate:
            t, j, mask, m = duplicate
            text += f"contrast {t} candidate {j} endpoint {next(iter(m))} mask {mask}\n"
        save(root / "witness.txt", text)
        print(text)


if __name__ == "__main__":
    main()

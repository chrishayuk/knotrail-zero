"""Assessment only. Never imported by the trainer."""

from players import (
    load,
    write,
    parents,
    cases,
    roots,
    out,
    forbidden,
    draw,
    key,
    Random,
    replay,
    advance,
    moves,
    outcome,
    probe,
    offers,
    vote,
    context,
    sha256,
)
from functools import lru_cache


def seen_training():
    seen = forbidden()
    for h in range(3):
        d = load(out / f"teach{h}.gz")
        for part in ("discovery", "qualification"):
            p = d["path"][part]["rows"]
            c = d["context"][part]["rows"]
            assert [r["id"] for r in p] == [r["id"] for r in d["cheap"][part]["rows"]]
            starts = set()
            for r in p + c:
                path = bytes.fromhex(r["id"])
                if len(path) > 54:
                    assert path[:54] in starts
                if path not in starts:
                    ident = key("o", replay("o", path))
                    assert ident not in seen
                    seen.add(ident)
                    starts.add(path)
    return seen


def branches(fits, local, x):
    answers = dict(A=[0] * 3, B=[1] * 3, rollout=[int(x[10] > 0)] * 3)
    for h in fits:
        for mode in ("strict", "bounded"):
            answers.setdefault(mode, []).append(int(h[mode]))
        for mode, obs in [("path", x), ("cheap", local)]:
            answers.setdefault(mode, []).append(vote(h["fits"][mode]["model"], obs))
        for mode, r in h["priority"]["trials"].items():
            take = False
            if r["granted"]:
                j, cut, v = r["rule"]
                take = (x[j] > cut) == v
            answers.setdefault(mode, []).append(int(take))
    return answers


def assess(p, b, fits):
    # Reuse cached parent offers across distinct policy traversals.
    @lru_cache(None)
    def visit(s, t, us):
        opts = moves("o", s)
        if not opts:
            return (outcome("o", s) == (1 if us else -1), b"")
        actions = b""
        if us:
            pair = offers(s, t)
            arm = policy
            if policy > 1:
                arm = (
                    0
                    if pair[0] == pair[1]
                    else vote(
                        fits[policy - 2]["fits"]["context"]["model"],
                        context("o", s, t, pair),
                    )
                )
            a = pair[arm]
            win, suffix = visit(advance("o", s, a), t + (a,), False)
            return win, bytes([a]) + suffix
        for a in opts:
            win, suffix = visit(advance("o", s, a), t + (a,), True)
            actions += suffix
            if not win:
                return False, actions
        return True, actions

    proofs = []
    for policy in range(5):
        visit.cache_clear()
        win, line = visit(b, p, True)
        proofs.append([int(win), line.hex()])
    visit.cache_clear()
    local = context("o", b, p, offers(b, p))
    x = probe(b, p)
    return dict(root=bytes(p).hex(), proofs=proofs, local=local, x=x)


if __name__ == "__main__":
    frozen = load(out / "frozen.json")
    assert frozen["parents"] == parents
    for h, r in enumerate(frozen["models"]):
        assert sha256((out / f"teach{h}.gz").read_bytes()).hexdigest() == r["sha"]
    seen = seen_training()
    for name, i in [("first", 0), ("second", 1), ("diagnostic", 2)]:
        rng = Random(919200 + i)
        rows = []
        for j in range(3 if i == 2 else 2048):
            if i == 2:
                p = tuple(roots[cases[j]])
                b = replay("o", p)
            else:
                p, b = draw(rng, seen)
            rows.append(assess(p, b, frozen["models"]))
            if len(rows) % 512 == 0:
                print(name, len(rows), flush=True)
        write(out / f"{name}.gz", rows)

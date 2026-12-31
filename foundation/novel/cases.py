"""Diagnostic selection and worst-response playback. No fitting here."""

from game import *
from model import decision
from audit import panel


def square(a):
    return "pass" if a == 64 else chr(65 + a % 8) + str(1 + a // 8)


@lru_cache(None)
def best(s):
    return max((-best(play(s, a)) for a in moves(s)), default=diff(s))


def worst(s, policy):
    def visit(s, own):
        if not moves(s):
            return (1 if own else -1) * diff(s), []
        if own:
            a = decision(s, policy) if len(moves(s)) > 1 else moves(s)[0]
            v, p = visit(play(s, a), False)
            return v, [a] + p
        lines = []
        for a in moves(s):
            v, p = visit(play(s, a), True)
            lines.append((v, [a] + p))
        return min(lines)

    return visit(s, True)


def display(s, turn):
    return "".join(
        "XO"[j ^ turn] if s[j] >> i & 1 else "."
        for i in range(64)
        for j in [int(bool(s[1] >> i & 1))]
    )


def build():
    fits = read(out / "refits.gz")
    ids = read(out / "confirm-index.json")["aliases"]
    data = []
    rows = panel("new-ends", 0) + panel("new-ends", 1)
    for i, h in [(70, 9), (488, 8), (14, 10)]:
        r = rows[i]
        s = replay(bytes.fromhex(r["path"]))
        table = {square(m): -best(play(s, m)) for m in moves(s)}
        branches = read(out / f"branches{h}.gz")
        proofs = read(out / f"contrasts{h}.gz")[i]
        case = dict(
            board=i,
            fit=h,
            offers=[square(direct(s, k)) for k in (1, 0, 2)],
            optimal=table,
            runs={},
        )
        for key in [
            "0",
            "1",
            "2",
            "3",
            "child",
            "early",
            "noMiddle",
            "noFirst",
            "linear",
        ]:
            chain = fits[h - 6]["main"][:]
            if key.isdigit():
                t = branches[int(key)]["trial"]
                chain[2] = t["spec"] if t["accepted"] else None
                expected = proofs[int(key)]
            else:
                chain = fits[h - 6][key]
                expected = r["players"][ids[h - 6][key]]
            margin, line = worst(s, chain)
            assert line[0] == bytes.fromhex(expected[0])[0] and (margin > 0) == bool(
                expected[1]
            )
            b = s
            states = [display(s, 0)]
            for j, m in enumerate(line):
                assert m in moves(b)
                b = play(b, m)
                states.append(display(b, (j + 1) % 2))
            case["runs"][key] = dict(margin=margin, states=states, line=line)
        data.append(case)
        print(
            i,
            h,
            table,
            [(k, square(y["line"][0]), y["margin"]) for k, y in case["runs"].items()],
        )
    save(out / "examples.json", data)


if __name__ == "__main__":
    build()

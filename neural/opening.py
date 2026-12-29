"""Independent prefixes and matched interventions. Labels never enter play."""

from crossover import Player, LAB, OUT
from player import position, result
from positions import labels
import random
import subprocess


def prefixes():
    rng = random.Random(247007)
    used = set()
    out = []
    for d, n in enumerate([1, 7, 49, 128, 128, 128, 128, 128]):
        while n:
            s = "".join(str(rng.randrange(7)) for _ in range(d))
            try:
                b = position(s)
            except ValueError:
                continue
            if b in used or result(b) is not None:
                continue
            used.add(b)
            out.append(s)
            n -= 1
    return out


def run():
    roots = prefixes()
    played = labels()
    lines = roots + [s for s, v in played.items() if len(set(v) - {"X"}) >= 2]

    def decisions(name):
        a = Player(name)
        out = a.choices(roots, range(len(roots)))
        a.close()
        return out

    d = decisions("direct")
    a = decisions("ARENA")
    info = (OUT / "played.txt").read_text().splitlines()[1:]
    cache = {s: (g, k, f) for s, _, g, k, f in map(str.split, info)}
    choices = subprocess.run(
        ["target/release/examples/opening"],
        input="\n".join(lines) + "\n",
        text=True,
        check=True,
        capture_output=True,
    ).stdout.splitlines()
    # Reference labels are loaded only after all moves have been generated.
    answers = subprocess.run(
        ["./pons", "-w", "-a"],
        cwd=LAB,
        input="".join("".join(str(int(c) + 1) for c in s) + "\n" for s in roots),
        text=True,
        check=True,
        capture_output=True,
    ).stdout.splitlines()
    assert len(answers) == len(roots)
    with (OUT / "opening.txt").open("w") as f:
        print(
            "source moves outcomes direct arena guided16_100_300_1000_uniform100_neutral100",
            file=f,
        )
        for i, (s, moves) in enumerate(zip(lines, choices, strict=True)):
            if i < len(roots):
                q, *scores = answers[i].split(" ")
                assert "".join(str(int(c) - 1) for c in q) == s
                values = "".join(
                    "X" if x == -1000 else "LDW"[1 + (x > 0) - (x < 0)]
                    for x in map(int, scores)
                )
                print("new", s or "-", values, d[i], a[i], moves, file=f)
            else:
                g, k, other = cache[s]
                assert moves[1] == g
                print("match", s, played[s], k, other, moves, file=f)


if __name__ == "__main__":
    run()

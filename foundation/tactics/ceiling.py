"""Diagnostic exhaustive forcing-language oracle. Never consulted by the player."""

from taclib import *
from audit8 import data

if __name__ == "__main__":
    roots = bank("roots")
    for tag, ps in [("fresh", roots), ("past", [p for p, *_ in data()])]:
        lines = subprocess.check_output(
            [W / "extract"], input="\n".join(ps) + "\n", text=True
        ).splitlines()
        z = []
        for p, t in zip(ps, lines, strict=True):
            q, *hits = t.split()
            assert q == p
            z.append(hits)
        save3("oracle" + tag, z)
        if tag == "fresh":
            # Only ungraded incumbents threatened or new constructive opportunities need further grades.
            g = bank("grades")
            pending = []
            for i, (hits, (a, *_)) in enumerate(zip(z, bank("fresh0"))):
                if str(i) not in g and any(len(s) % 2 or int(s[0]) == a for s in hits):
                    pending.append(i)
            qs = ["".join(str(int(c) + 1) for c in ps[i]) for i in pending]
            out = {}
            if qs:
                book = os.getenv("DIRECT_BOOK", "../../work/crossover/7x6.book")
                raw = subprocess.check_output(
                    ["work/rc2/pons", "-a", "-w", "-b", book],
                    input="\n".join(qs) + "\n",
                    text=True,
                    timeout=270,
                )
                for i, q, line in zip(pending, qs, raw.splitlines(), strict=True):
                    state, *vals = line.split()
                    assert state == q
                    out[str(i)] = [None if v == "-1000" else sign(int(v)) for v in vals]
            save3("extra", out)
        print(tag, sum(map(len, z)), len(out))

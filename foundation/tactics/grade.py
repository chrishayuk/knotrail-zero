"""Post-freeze independent solver assessment. Does not touch graph installation."""

from taclib import *

roots = bank("roots")
used = set()
for h in range(6):
    used.update(i for i, (a, z, hits) in enumerate(bank("fresh" + str(h))) if hits)
book = os.getenv("DIRECT_BOOK", "../../work/crossover/7x6.book")
answers = {}
for j in range(0, len(used), 250):
    check()
    keys = sorted(used)[j : j + 250]
    qs = ["".join(str(int(m) + 1) for m in roots[i]) for i in keys]
    out = subprocess.check_output(
        ["work/rc2/pons", "-a", "-w", "-b", book],
        input="\n".join(qs) + "\n",
        text=True,
        timeout=180,
    )
    for i, q, line in zip(keys, qs, out.splitlines(), strict=True):
        p, *v = line.split()
        assert p == q and len(v) == 7
        answers[str(i)] = [None if x == "-1000" else sign(int(x)) for x in v]
    print(len(answers), flush=True)
save3("grades", answers)

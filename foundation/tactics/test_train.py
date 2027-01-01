from policy import *

for h in range(6):
    with loadgraph(h) as f:
        flags = Counter()
        library = {tuple(r[0]) for r in f.rules}
        for p, m, proofs in bank("mined" + str(h)):
            a, z, gate, hits = f.lookup(p)
            assert a == m and not gate & 128
            observed = {s for i, fl, s in hits}
            expect = {s for s in proofs if normal(s) in library}
            assert observed == expect, (p, observed - set(proofs))
            for i, fl, s in hits:
                if not fl & 1:
                    continue
                flags["yes" if len(s) % 2 else "no"] += 1
                if len(s) % 2:
                    for j in range(2, len(s), 2):
                        q = p + s[:j]
                        assert f.decide(q, "priority", s[j:])[0] == int(s[j])
                elif int(s[0]) == a:
                    flags["veto"] += 1
        print(h, flags, flush=True)

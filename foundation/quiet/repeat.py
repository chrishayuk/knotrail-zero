from runner import *
from examine import fresh

if __name__ == "__main__":
    ps = fresh(65536, 31809227, getq("roots") + getq("starts"))
    put("rep", ps)
    grades = set()
    for h in range(6):
        with reopen(h) as (g, f):
            ix = index_program(g)
            rows = {}
            for i, p in enumerate(ps):
                if not recognise(ix, p):
                    continue
                hits, a, z, flags = f(p)
                v = [choose_step(g, hits, a, z, flags, k)[0] for k in modes3]
                rows[str(i)] = [a, v, hits]
                grades.add(i)
            put(f"rep{h}", rows)
            print(h, len(rows), flush=True)
    put("which", sorted(grades))

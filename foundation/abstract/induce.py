"""Induction from autonomous proofs alone. No external outcome labels."""

from archive import *
from collections import defaultdict
from itertools import combinations


def shape(cols):
    return [cols.index(c) for c in cols]


def geometry(clauses):
    out = set()
    for _, terms in clauses:
        for x in range(7):
            for y in range(6):
                pts = [(x, y)] + [(x + a, y + b) for a, b, z in terms]
                if all(0 <= u < 7 and 0 <= v < 6 for u, v in pts):
                    out.add(tuple(sorted(pts)))
    assert len(out) == 69
    return out


def induce(h):
    oldproof = old(f"proof{h}")
    facts = read("learn")
    lines = geometry(facts["clauses"])
    g = old(f"compiled{h}")
    s = g["strategy"]
    stock = defaultdict(list)

    def mine(p, node, d, k, path):
        a, ch = s[node]
        if not ch:
            return
        q = p + str(a)
        mine_cells = set()
        enemy = set()
        ht = [0] * 7
        for i, c in enumerate(map(int, q)):
            (mine_cells if i % 2 == len(p) % 2 else enemy).add((c, ht[c]))
            ht[c] += 1
        holes = set()
        for w in lines:
            gaps = set(w) - mine_cells
            if len(gaps) == 1 and not gaps & enemy:
                holes.update(gaps)
        open_now = [c for c in range(7) if (c, ht[c]) in holes]
        more = [j for j, t in enumerate(ch) if t >= 0 and s[t][1]]
        ends = []
        if not more:
            ends.extend((0, [u, v]) for u, v in combinations(open_now, 2))
            ends.extend((1, [u, u]) for u in open_now if (u, ht[u] + 1) in holes)
        if not open_now and more:
            for u in range(7):
                if all(s[ch[j]][0] == u for j in more) and all(
                    (u, ht[u] + l) in holes for l in [1, 2]
                ):
                    ends.append((2, [u, u]))
        for kind, pair in ends:
            # Retain both the standalone suffix and the parent using it.
            for prefix, ban in [([], False), (path, d)]:
                v = prefix + [a] + pair
                key = (int(ban), kind, tuple(shape(v)))
                if [k, v] not in stock[key]:
                    stock[key].append([k, v])
        if len(more) == 1 and more == open_now:
            j = more[0]
            mine(q + str(j), ch[j], d, k, path + [a, j])

    for k, (_, head, veto, _) in enumerate(g["rules"]):
        p = oldproof[k][0]
        mine(
            p + ("" if veto < 0 else str(veto)),
            head,
            veto >= 0,
            k,
            [] if veto < 0 else [veto],
        )
    rows = []
    for (d, kind, pat), obs in sorted(
        stock.items(), key=lambda r: (len(r[0][2]), r[0])
    ):
        if len(pat) - d not in [3, 5]:
            continue
        src = sorted({k for k, v in obs})
        suffix = -1
        if d or len(pat) > 3:
            # Composition requires a matching ending observed in a different proof.
            suffix = next(
                (
                    i
                    for i, (b, t, sig, _, ev, _) in enumerate(rows)
                    if not b
                    and t == kind
                    and sig == shape(pat[-3:])
                    and len(set(ev + src)) > 1
                ),
                -1,
            )
            if suffix < 0:
                continue
        rows.append(
            [d, kind, list(pat), sorted({tuple(v) for k, v in obs}), src, suffix]
        )
    record(
        f"bank{h}",
        json.loads(json.dumps(dict(clauses=facts["clauses"], patterns=rows))),
    )
    # Join only on the shared action, without copying an entire training rule.
    from itertools import product

    known = {tuple(r[2]) for r in rows if not r[0]}
    for deny, kind, pat, fixed, src, child in list(rows):
        if deny or len(pat) != 5:
            continue
        for j, (b, t, last, _, ev, _) in enumerate(list(rows)):
            if b or len(last) != 3 or not set(ev) - set(src):
                continue
            for a, c in product(range(5), repeat=2):
                if shape([pat[2], a, c]) != last:
                    continue
                new = shape(pat[:3] + [a, c])
                if tuple(new) in known:
                    continue
                known.add(tuple(new))
                rows.append([0, t, new, [], src, j])
    return json.loads(json.dumps(dict(clauses=facts["clauses"], patterns=rows)))


if __name__ == "__main__":
    for h in range(6):
        g = induce(h)
        record(f"joined{h}", g)
        print(
            h,
            len(g["patterns"]),
            (
                [
                    (d, t, "".join(map(str, s)), len(ev), j)
                    for d, t, s, _, ev, j in g["patterns"]
                ]
                if h == 0
                else ""
            ),
        )

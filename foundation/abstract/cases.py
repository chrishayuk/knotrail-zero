from archive import *
from check import legal, win, signature
from bindings import continue_plan, incidence
from collections import Counter


def execute(p, row):
    plays = {}
    c = Counter()

    def play(q, a, token):
        assert str(a) in legal(q)
        plays[q] = a
        s = q + str(a)
        if win(s):
            c[len(s) - len(p)] += 1
            return
        assert legal(s) and token
        for j in legal(s):
            assert not win(s + j)
            play(s + j, *continue_plan(token, int(j)))

    play(p, row[3], row)
    return plays, c


def cards():
    result = []
    for i, h in [(4640, 2), (2395, 1), (4499, 1)]:
        p = old("roots")[i]
        y = old("newgrades")[i]
        a, v, hits = read("scope" + str(h))[i]
        r = hits[0][0]
        assert v[0] == r[3] and y[a] < 1 and y.count(1) == 1 and y[v[0]] == 1
        assert not read("ceiling")[str(i)][3]
        plays, lines = execute(p, r)
        result.append(
            dict(
                i=i,
                h=h,
                p=p,
                title=f"Board {i:,}",
                edge=read("graph" + str(h))["edges"][r[0]],
                old=a + 1,
                move=v[0] + 1,
                plays=plays,
                n=sum(lines.values()),
            )
        )
        print(i, lines)
    return result


def verify():
    s = read("quietCut")
    assert [r["off"][0][0] for r in s["experiments"]] == [3, 3, 5] and s["on"] == s[
        "back"
    ]
    assert [r["edge"] for r in s["experiments"][:2]] == [20, 6]
    assert s["on"][0][1] == read("scope2")[4640][2][0][0]
    s = read("cuts")
    for j, i in enumerate([2395, 4499]):
        p = old("roots")[i]
        assert s["on"][j][1] == read("scope1")[i][2][0][0]
        assert s["on"] == s["back"] and s["on"][j][0] == 3
        alt = s["experiments"][0]["off"][j]
        assert alt[0] == 3 and alt[1][0] == 46
        execute(p, alt[1])
        assert read("joint")[1][2][j] == [4, None]
    ch = read("learn")["clauses"]
    expected = set()
    for i in range(7):
        for j in range(6):
            for a, b in [(1, 0), (0, 1), (1, 1), (1, -1)]:
                points = [(i + a * n, j + b * n) for n in range(4)]
                if all(0 <= x < 7 and 0 <= y < 6 for x, y in points):
                    expected.add(sum(1 << (7 * x + y) for x, y in points))
    assert sorted(expected) == incidence(ch)
    print("Line families remaining after individual clause deletions")
    each = []
    for k in range(13):
        pt = set()
        for _, conditions in ch[:k] + ch[k + 1 :]:
            for i in range(7):
                for j in range(6):
                    v = [(i, j)] + [(i + x, j + y) for x, y, _ in conditions]
                    if all(0 <= x < 7 and 0 <= y < 6 for x, y in v):
                        pt.add(sum(1 << (7 * x + y) for x, y in v))
        each.append(len(pt))
    print(each)


if __name__ == "__main__":
    verify()
    record("cards", cards())

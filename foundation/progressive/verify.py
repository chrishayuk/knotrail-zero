"""Use the original independent ray scanner to check every actual path."""

from analyse import *
import subprocess

scratch = Path("work/progressive")
scanner = scratch / "rays"


def scan(lines):
    counts = json.loads(
        subprocess.check_output([scanner], input="\n".join(lines) + "\n", text=True)
    )
    assert sum(counts) == len(lines)
    return counts[1]


def line(x, seat):
    return f"G {x[0]} {x[1]*(-1)**seat}"


def teach(tr, h, j):
    d = get(f"teach-{h}-{j}.gz")
    roots = tr[h]["bands"][j]
    lines = []
    assert (
        d["A"]["extra"] % 32 == 0
        and d["A"]["extra"] <= 512
        and d["inherited"]["extra"] == 0
    )
    for t, v in d.items():
        assert len(v["lines"]) == 640 + v["extra"] and len(v["second"]) == 128
        for i, actions in enumerate(v["lines"]):
            lines.append("R " + roots[i])
            seen = []
            for z in actions:
                assert len(z) == 2 and z[0][0][:2] == z[1][0][:2]
                seen.append(z[0][0][:2])
                lines.extend(f"L {p} {n}" for p, n in z)
            assert len(seen) >= 2 and sorted(set(seen)) == seen
            if 512 <= i < 640:
                second = v["second"][i - 512]
                assert [p[:2] for p, n in second] == seen
                lines.extend(f"L {p} {n}" for p, n in second)
            if t == "A" and i < 640:
                other = d["inherited"]["lines"][i]
                assert [z[0][0][:2] for z in other] == seen
    return scan(lines)


def dev(tr, h):
    v = get(f"fit-{h}.gz")
    checks = []
    totals = {k: [0, 0] for k in v["totals"]}
    for p, pair in zip(tr[h]["dev"], v["games"], strict=True):
        checks.append("R " + p)
        for seat, d in enumerate(pair):
            for name, x in d.items():
                checks.append(line(x, seat))
                totals[name][0] += x[1]
                totals[name][1] += x[2]
    assert totals == v["totals"]
    c = v["records"][-1]["definition"]["choice"]
    assert max(range(16, 33), key=lambda n: totals["cut" + str(n)][0]) == c["cut"]
    return scan(checks)


def local_scan():
    count = 0
    for h, groups in enumerate(get("exam.gz")["local"]):
        for j, ps in enumerate(groups):
            checks = []
            for p, r in zip(ps, get(f"local-{h}-{j}.gz"), strict=True):
                assert p == r["root"]
                checks.append("R " + p)
                for key, lines in r["lines"].items():
                    assert len(lines) == 2 and all(
                        int(x[:2], 16) == int(key) for x, t in lines
                    )
                    checks.extend(f"L {x} {t}" for x, t in lines)
            count += scan(checks)
    return count


def exam(k):
    ids = get(k + ".json")
    checks = []
    for r in rows(k):
        checks.append("R " + r["root"])
        for s, q in enumerate(r["seats"]):
            games = q["games"]
            checks.extend(line(x, s) for x in games)
            assert {i for d in ids for i in d.values()} == set(range(len(games)))
            for idx, x in q.get("handoff", {}).items():
                n = x[2]
                assert x[0][: n * 2] == games[int(idx)][0][: n * 2]
                assert (
                    x[3]
                    or sum(m != 64 for m in bytes.fromhex(r["root"] + x[0][: n * 2]))
                    == 44
                )
                checks.append(line(x, s))
            for x in q.get("head", []):
                checks.append(line(x, s))
    return scan(checks)


if __name__ == "__main__":
    scratch.mkdir(exist_ok=True, parents=True)
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            "foundation/novel/independent.rs",
            "-o",
            scanner,
        ],
        check=True,
    )
    tr = get("training.gz")
    for kind in sys.argv[1:] or [
        "teach",
        "dev",
        "one",
        "two",
        "local",
        "uct300",
        "uct1000",
        "azg",
        "edax",
    ]:
        if kind == "teach":
            n = sum(teach(tr, h, j) for h in range(6) for j in range(4))
        elif kind == "dev":
            n = sum(dev(tr, h) for h in range(6))
        elif kind == "local":
            n = local_scan()
        else:
            n = exam(kind)
        print(kind, n, flush=True)
        put(kind + "-check.json", n)

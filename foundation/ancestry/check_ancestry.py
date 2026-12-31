"""Reconstruct each learning request, verify closure and replay games without outcome access."""

from origins import g, lab, out, depths, arms, training, screening, exams, teach, fetch
from acquisition import build, freeze
from prospect import chain, qualification
from examine import evaluate, summary
from paired import row, request
from authority import decide
from verify_control import audit, live, key, replay
from collections import Counter
from itertools import combinations
from pathlib import Path
import tempfile
import gzip
import subprocess
import sys


def verify_worker(data, meta, k, node, online):
    assert g.digest(data) == node["source"]
    fit = node["model"]
    assert len(set(z["group"] for z in data)) == fit["groups"]
    projections = [list(p) for j in range(3) for p in combinations(range(4), j)]
    assert projections == [v["keys"] for v in fit["scores"]]
    for rec in fit["scores"]:

        def bucket(z):
            return tuple(z["attrs"][j] for j in rec["keys"])

        totals, held = Counter(), Counter()
        for z in data:
            totals[bucket(z)] += z["gain"]
            held[z["group"], bucket(z)] += z["gain"]
        granted = [z for z in data if totals[bucket(z)] > held[z["group"], bucket(z)]]
        assert (
            len(totals) == rec["cells"]
            and len(granted) == rec["invoked"]
            and sum(z["gain"] for z in granted) == rec["gain"]
        )
    best = max((s["gain"], -len(s["keys"])) for s in fit["scores"])
    assert fit["selected"] == [
        s["keys"] for s in fit["scores"] if (s["gain"], -len(s["keys"])) == best
    ]
    probes = [
        row(meta, dict(group="unseen", event=f"q-{i}", offer=f"grant-{i}"), i)
        for i in range(16)
    ]
    for i, q in enumerate(probes):
        permits = []
        for keys in fit["selected"]:
            gains = [
                r["gain"]
                for r in data
                if all(r["attrs"][j] == q["attrs"][j] for j in keys)
            ]
            permits.append(sum(gains) > 0)
        assert int(all(permits)) == node["decision"][i]
    if online:
        with tempfile.TemporaryDirectory(dir=lab) as folder:
            file = Path(folder) / "restored"
            blob = gzip.decompress((lab / (k + ".core.gz")).read_bytes())
            assert len(blob) == node["bytes"]
            file.write_bytes(blob)
            result = request(file, "predict", pin=fit["pin"], rows=probes)
            assert node["queries"] == g.digest(result["events"])
    return {
        field: node[field]
        for field in ("model", "decision", "queries", "source", "bytes", "cpu")
    }


def ancestry(h, online):
    m = fetch(f"model{h}")
    seen = set()

    def verify(data, meta, k):
        seen.add(k)
        return verify_worker(data, meta, k, m["nodes"][k], online)

    assert build(h, verify) == m
    assert seen == {k for k, z in m["nodes"].items() if z["model"]}
    for k, n in m["nodes"].items():
        closure = set(n["direct"])
        for p in n["origin"]:
            for child in p["labels"]:
                c = m["nodes"][child]
                assert c["t"] > n["t"]
                closure.update(c["closure"])
        assert sorted(closure) == n["closure"]
    return len(seen)


def matches():
    old = teach.programs()
    counter = 0
    for h in range(6):
        m = fetch(f"model{h}")
        for j in (0, 1):
            panel = fetch(f"x{j}")
            for d in depths:
                for i, method in enumerate(arms[:-1]):
                    model = chain(m, d, method)
                    root, pairs = panel[4 * h + i]
                    source = (i + h + j + d) % 12
                    for seat, s in enumerate(pairs[source]):
                        t = decide(s, model)
                        assert live(root, seat, old[source], model, d) == (*s[t][:2], t)
                        counter += 1
    return counter


def check(online):
    assert freeze() == g.load(out / "freeze.json") and qualification() == g.load(
        out / "qualified.json"
    )
    roots = set()
    paths = {}
    count = 0
    for name, _, size in training() + screening() + exams():
        p = fetch(name)
        assert len(p) == size
        for root, _ in p:
            k = key("o", replay("o", bytes.fromhex(root)))
            assert k not in roots
            roots.add(k)
        n, rec = audit(p)
        count += n
        assert not rec.keys() & paths.keys()
        paths.update(rec)
    if online:
        seen = set(g.load(lab / "excluded.gz"))
        assert not roots.intersection(seen)
        for name, seed, size in training() + screening() + exams():
            rng = g.Random(seed)
            starts = [
                bytes(g.fresh(rng, seen, 8 + 8 * (i % 2))[0]).hex() for i in range(size)
            ]
            assert starts == [root for root, _ in fetch(name)]
    with tempfile.TemporaryDirectory() as d:
        exe = Path(d) / "audit"
        subprocess.run(
            ["rustc", "--edition=2021", "-O", "foundation/cup/audit.rs", "-o", exe],
            check=True,
        )
        assert list(paths.values()) == list(
            map(
                int,
                subprocess.check_output(
                    [exe], input="".join("o " + s + "\n" for s in paths), text=True
                ).split(),
            )
        )
    print("paired openings and trajectories", len(roots), len(paths), flush=True)
    data = evaluate()
    assert data == fetch("effects") and summary(data) == g.load(out / "summary.json")
    for h in range(6):
        for d in ("1", "2"):
            assert (
                data[d][h]["direct"]["openings"] == data[d][h]["ancestral"]["openings"]
            )
        for arm in ("reused", "direct", "ancestral", "cross"):
            assert data["1"][h][arm]["openings"] == data["1"][h]["reused"]["openings"]
    fits = []
    for h in range(6):
        fits.append(ancestry(h, online))
        print("reconstructed", h, fits[-1], flush=True)
    g.write(
        out / "audit.json",
        dict(roots=len(roots), records=count, unique=len(paths), fits=fits),
    )
    if online:
        games = matches()
        print(games, "live games matched")
        g.write(out / "live.json", dict(restored=sum(fits), games=games))


if __name__ == "__main__":
    check("--offline" not in sys.argv)

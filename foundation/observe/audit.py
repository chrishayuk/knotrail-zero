"""Independent checks of the recorded terminal paths, gates and selection arithmetic."""

from lab import g, out, work, offers, load, gains, starts
from foundation.observe.learn import predict, attrs, teaching, methods, row
from foundation.observe.investigation import training, readouts
from foundation.observe.replicate import new_roots
from foundation.observe.probes import discover
from foundation.observe.qualify import run
from foundation.observe.challenge import challenge
from foundation.observe.cross import assess
from foundation.observe.view import field, render
from world import replay, moves, key
from paired import request
import subprocess
import sys
import tempfile
import gzip
from statistics import mean
from pathlib import Path
import numpy as np


def gate(m, data, panel, online, investigate=False):
    assert g.digest(data) == m["source"]
    fitted = m["record"]
    sample = []
    for j, seat, z in offers(panel):
        bits = readouts(z[5][2:10]) if investigate else attrs(z[:5], m["program"])
        sample.append(row(m["meta"], panel[j][0], seat, bits))
    assert set(r["group"] for r in data).isdisjoint(r["group"] for r in sample)
    if online:
        with tempfile.TemporaryDirectory(dir=work) as d:
            db = Path(d) / "copy"
            db.write_bytes(
                gzip.decompress((work / (m["source"] + ".core.gz")).read_bytes())
            )
            assert db.stat().st_size == m["bytes"]
            result = request(db, "predict", pin=fitted["pin"], rows=sample)["events"]
            assert len(result) == len(sample)
            for event, query in zip(result, sample):
                assert not event["group_overlap"] and event["event"] == query["event"]
                score, allow = predict(m, query["attrs"])
                assert (event["choice"] == query["offer"]) == bool(allow)
                estimates = [v["offers"][0]["estimate"] for v in event["votes"]]
                assert abs(mean([e[0] for e in estimates if e] or [0]) - score) < 1e-9
    for proj in m["projections"]:
        keys = proj["keys"]
        for q in sample[:32]:
            label = "".join(str(q["attrs"][j]) for j in keys)
            y = [
                r["gain"]
                for r in data
                if all(r["attrs"][j] == q["attrs"][j] for j in keys)
            ]
            assert proj["means"].get(label) == (mean(y) if y else None)
    return len(sample)


def collect(panel, ledger, roots, confirm=False):
    count = 0
    for root, _, pair in panel:
        ident = key("o", replay("o", bytes.fromhex(root)))
        assert ident not in roots
        roots.add(ident)
        baseline = []
        for seat, z in enumerate(pair):
            assert z[0].startswith(root)
            if len(z) == 2:
                lines = [z]
            else:
                prefix, n, acts, x, fields, paths = z
                assert len(paths) == (34 if confirm else 18)
                b = replay("o", bytes.fromhex(prefix))
                assert len(prefix) // 2 % 2 == seat and 16 <= n == b.count(".") <= 40
                assert (
                    set(acts) <= set(moves("o", b))
                    and len(set(acts)) == 2
                    and len(fields) == 254
                )
                assert field(b) == fields[40]
                assert 15883 < x[0] <= 57272
                assert all(
                    int(s[:2], 16) == acts[i % 2] for i, (s, v) in enumerate(paths)
                )
                lines = [(prefix + s, v) for s, v in paths]
            for path, v in lines:
                assert ledger.setdefault(path, v * (-1) ** seat) == v * (-1) ** seat
                count += 1
            baseline.append(lines[0][0])
        assert baseline[0] == baseline[1]
    return count


def manual(panel, models):
    # Second implementation via sorting and fractional inclusion.
    vals = []
    for m in models:
        blocks = []
        for start in range(0, 512, 16):
            ranked = []
            for j, seat, z in offers(panel[start : start + 16]):
                gate = m["gates"]["learned"]
                x = attrs(z[:5], gate["program"])
                score = round(predict(gate, x)[0], 12)
                y = sum(gains(z)[1:]) / 8
                ranked.append((score, y))
            k = (len(ranked) + 2) // 4
            cut = sorted(ranked, reverse=True)[k - 1][0]
            a = [v for x, v in ranked if x > cut]
            b = [v for x, v in ranked if x == cut]
            blocks.append(
                (sum(a) + (k - len(a)) * mean(b) - k * mean(v for x, v in ranked))
                * 100
                / 32
            )
        vals.append(blocks)
    primary = g.load(out / "report.json")["summary"]["learned"]["gain_vs_random"]
    assert np.allclose(np.mean(vals, 1), primary["fits"], atol=1e-10, rtol=0)


def audit(online):
    allpanels = []
    for part in ("discovery", "private"):
        allpanels.extend((load(part, h), False) for h in range(8))
    exam = load("exam", 8) + load("exam", 9)
    confirm = load("confirm", 0) + load("confirm", 1)
    allpanels.extend(
        [(exam, False), (confirm, True), (load("cross", 0) + load("cross", 1), True)]
    )
    if online:
        for h, expected in starts():
            panel = (
                (load("discovery", h) + load("private", h))
                if h < 8
                else load("exam", h)
            )
            assert expected == [(r, i) for r, i, _ in panel]
        for h, expected in new_roots():
            assert expected == [(r, i) for r, i, _ in load("confirm", h)]
        for h, expected in new_roots(True):
            assert expected == [(r, i) for r, i, _ in load("cross", h)]
    ledger = {}
    roots = set()
    n = sum(collect(p, ledger, roots, c) for p, c in allpanels)
    with tempfile.TemporaryDirectory() as d:
        exe = Path(d) / "audit"
        subprocess.run(
            ["rustc", "--edition=2021", "-O", "foundation/cup/audit.rs", "-o", exe],
            check=True,
        )
        scores = subprocess.check_output(
            [exe], input="".join("o " + p + "\n" for p in ledger), text=True
        )
        assert list(map(int, scores.split())) == list(ledger.values())
    print("checked terminals", n, len(ledger), flush=True)
    models = []
    decisions = 0
    for h in range(8):
        book = discover(load("discovery", h), h)
        assert g.digest(book) == g.digest(g.load(out / f"book{h}.json")["methods"])
        models.append(g.load(out / f"model{h}.json"))
        for m in methods:
            decisions += gate(models[-1]["gates"][m], teaching(h, m)[2], exam, online)
        decisions += gate(
            g.load(out / "investigation.json")[h], training(h)[1], confirm, online, True
        )
        print("history", h, flush=True)
    assess()
    render()
    manual(exam, models)
    run()
    g.write(out / "challenge.json", challenge(confirm))
    g.write(
        out / "all-audit.json",
        dict(records=n, unique=len(ledger), roots=len(roots), decisions=decisions),
    )


if __name__ == "__main__":
    audit("--offline" not in sys.argv)

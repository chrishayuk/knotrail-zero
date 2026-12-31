"""Frozen experimental Learn consumer. Each producer has an entirely disjoint teaching panel."""

from teach import g, out, lab
from authority import decide, context
from control_metrics import frozen
from pathlib import Path
import hashlib
import subprocess
import tempfile
import json
import os

exe = Path(os.environ.get("LEARN_AUTHORITY", "/private/tmp/learn-authority-v1"))
pin = "d213afee47a18207d04ab8df064e3ccf6cebf0a49acf5b4c36255ba2fbfee37b"


def request(db, op, **kw):
    assert hashlib.sha256(exe.read_bytes()).hexdigest() == pin
    reply = json.loads(
        subprocess.check_output(
            [exe, db],
            input=json.dumps(dict(op=op, **kw)) + "\n",
            text=True,
            timeout=160,
        )
    )
    assert reply["ok"], reply.get("error")
    return reply


def fields(k, suffix):
    return dict(
        arm="grant",
        permission="first-then-frozen-stop-on-refusal",
        pin=g.digest([k, suffix, g.load(out / "pin.json")]),
        base=0,
    )


def row(info, identity, i):
    return dict(**info, **identity, attrs=[(i >> j) & 1 for j in range(4)])


def teaching(k, suffix, n):
    info = fields(k, suffix)
    ids = [(k + offset) % 6 for offset in range(1, n + 1)]
    assert k not in ids
    rows = []
    for j in ids:
        for root, pairs in g.load(out / f"panel{j}.gz"):
            for i, pair in enumerate(pairs):
                for seat, s in enumerate(pair):
                    if len(s) == 1:
                        continue
                    event = f"{root}-{i}-{seat}"
                    r = row(
                        info,
                        dict(group=root, event=event, offer=event + "-yes"),
                        context(s[0]),
                    )
                    r["gain"] = (s[1 + decide(s[1:], suffix)][1] - s[0][1]) / 2
                    rows.append(r)
    assert len({r["event"] for r in rows}) == len(rows)
    return rows


def queries(k, suffix):
    return [
        row(
            fields(k, suffix),
            dict(group=f"probe-{i}", event=f"q-{i}", offer=f"grant-{i}"),
            i,
        )
        for i in range(16)
    ]


def fit_model(k, suffix, n, mode):
    rows = teaching(k, suffix, n)
    with tempfile.TemporaryDirectory(dir=lab) as d:
        db = Path(d) / "learn"
        m = request(db, "fit", rows=rows, mode=mode)
        reopened = request(db, "read", pin=m["pin"])
        for key in ("pin", "selected", "scores"):
            assert m[key] == reopened[key]
        probes = queries(k, suffix)
        assert all("gain" not in p for p in probes)
        answers = request(db, "predict", rows=probes, pin=m["pin"])["events"]
        assert len(answers) == 16
        for a, q in zip(answers, probes):
            assert (
                not a["group_overlap"]
                and a["event"] == q["event"]
                and a["choice"] in (None, q["offer"])
            )
        return dict(
            producer=k,
            n=n,
            mode=mode,
            rows=len(rows),
            source=g.digest(rows),
            fit=m,
            answers=answers,
            grant=[int(a["choice"] is not None) for a in answers],
        )


def learn_all():
    models = frozen()
    for n in [1, 5]:
        for k, h in enumerate(models["histories"]):
            suffix = h["tables"]["learn_deployment"][1:]
            for mode in ["pooled", "context"]:
                file = out / f"native-{n}-{k}-{mode}.gz"
                if not file.exists():
                    g.write(file, fit_model(k, suffix, n, mode))
                m = g.load(file)
                assert m["source"] == g.digest(teaching(k, suffix, n))
                print(n, k, mode, m["rows"], m["fit"]["selected"], flush=True)
    g.write(out / "native-seal.json", seal())


def seal():
    return dict(
        worker=pin,
        records={p.name: g.digest(g.load(p)) for p in out.glob("native-*-*-*.gz")},
        models=g.digest(frozen()),
    )


if __name__ == "__main__":
    learn_all()

"""Native contextual discovery over private groups. No final examination access."""

from lab import out, g, work, offers, coarse, gains, load
from probes import values
from paired import request, pin
from acquisition import cpu
import gzip
import tempfile
from pathlib import Path
import numpy as np

methods = ("learned", "flat", "centre", "random", "sham", "parents", "coarse")


def local(z):
    x = z[3]
    return (
        coarse(z)
        + [(z[1] - 28) / 12, x[0] / (100000 + x[0]), x[2] / (250000 + x[2])]
        + [v / 8 for v in x[5:9] + x[11:15]]
    )


def attrs(z, program):
    return coarse(z) if program is None else values(z, program)


def ridge(x, y):
    a = np.array(x, dtype=float)
    c = a - a.mean(axis=0)
    w = np.linalg.solve(c.T @ c + 10 * np.eye(c.shape[1]), c.T @ y)
    return [float(y.mean() - a.mean(axis=0) @ w), w.tolist()]


def row(meta, root, seat, x):
    event = f"{root}-{seat}"
    return dict(**meta, group=root, event=event, offer=event + "-yes", attrs=x)


def teaching(h, name):
    book = g.load(out / f"book{h}.json")
    panel = load("private", h)
    assert {r for r, _, _ in panel}.isdisjoint({r for r, _, _ in load("discovery", h)})
    if name == "parents":
        program = book["methods"]["learned"]["program"][:8]
    elif name == "coarse":
        program = None
    else:
        program = book["methods"][name]["program"]
    identity = g.digest(
        [pin, book["panel"], program, g.load(out / "native.json"), name, h]
    )
    meta = dict(pin=identity, permission="one-then-A-tape8", arm="correct", base=0)
    data = [
        dict(
            row(meta, panel[j][0], seat, attrs(z, program)), gain=sum(gains(z)[1:]) / 8
        )
        for j, seat, z in offers(panel)
    ]
    return meta, program, data


def key(bits, keys):
    return "".join(str(bits[j]) for j in keys)


def compile_projection(rows, keys):
    cells = {}
    for r in rows:
        k = key(r["attrs"], keys)
        cells.setdefault(k, []).append(r["gain"])
    return dict(keys=keys, means={k: sum(y) / len(y) for k, y in cells.items()})


def predict(model, bits):
    results = [p["means"].get(key(bits, p["keys"])) for p in model["projections"]]
    scores = [y for y in results if y is not None]
    return sum(scores) / max(1, len(scores)), int(
        all(y is not None and y > 0 for y in results)
    )


def fit(h, name):
    meta, prog, data = teaching(h, name)
    return fit_rows(meta, prog, data)


def fit_rows(meta, prog, data):
    signature = g.digest(data)
    dbfile = work / f"{signature}.core.gz"
    cache = work / f"{signature}.json"
    if not cache.exists():
        start = cpu()
        with tempfile.TemporaryDirectory(dir=work) as d:
            db = Path(d) / "learn"
            fitted = request(db, "fit", rows=data, mode="context")
            opened = request(db, "read", pin=fitted["pin"])
            for k in ("scores", "selected", "pin"):
                assert fitted[k] == opened[k]
            raw = db.read_bytes()
            temp = dbfile.with_suffix(".partial")
            temp.write_bytes(gzip.compress(raw, mtime=0))
            temp.replace(dbfile)
        g.write(cache, [fitted, len(raw), cpu() - start])
    fitted, n, seconds = g.load(cache)
    assert len(gzip.decompress(dbfile.read_bytes())) == n
    return dict(
        meta=meta,
        program=prog,
        source=signature,
        record=fitted,
        bytes=n,
        cpu=seconds,
        projections=[compile_projection(data, keys) for keys in fitted["selected"]],
    )


def freeze():
    return dict(
        worker=pin,
        native=g.load(out / "native.json"),
        histories=[
            [
                g.digest(g.load(out / f"{name}{h}.{ext}"))
                for name, ext in [
                    ("discovery", "gz"),
                    ("private", "gz"),
                    ("book", "json"),
                    ("model", "json"),
                ]
            ]
            for h in range(8)
        ],
    )


if __name__ == "__main__":
    for h in range(8):
        panel = load("private", h)
        book = g.load(out / f"book{h}.json")
        assert book["panel"] == g.digest(load("discovery", h))
        models = {m: fit(h, m) for m in methods}
        y = np.array([sum(gains(z)[1:]) / 8 for _, _, z in offers(panel)])
        slopes = {
            name: ridge([extract(z) for _, _, z in offers(panel)], y)
            for name, extract in [
                ("local", local),
                ("ridge", lambda z: attrs(z, models["learned"]["program"])),
            ]
        }
        g.write(out / f"model{h}.json", dict(gates=models, slopes=slopes))
        print(h, models["learned"]["record"]["selected"], flush=True)
    g.write(out / "freeze.json", freeze())

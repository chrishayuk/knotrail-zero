"""Rebuild all training roots, trees, proof digests and pins in independent scratch."""

import common4 as c, importlib.util

spec = importlib.util.spec_from_file_location("disagree_train", c.A / "acquire.py")
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)
import tempfile, os

with tempfile.TemporaryDirectory(dir=c.J) as td:
    w = c.Path(td)
    receipts = c.L
    for x in ["fit", "trace"]:
        (w / x).symlink_to((c.J / x).resolve())
    a.L = c.L = w
    a.J = c.J = w
    a.committee = [a.Forest(a.prefix(h)) for h in range(6)]
    for h in range(6):
        a.history(h)
        for tag in ["prefix", "first", "tape"] + c.arms:
            f = f"{tag}{h}.gz"
            assert a.read(w / f) == a.read(receipts / f), f
        print("reproduced", h, flush=True)

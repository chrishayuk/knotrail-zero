"""Standalone tactical extension. Receives just a graph and the generic kernels."""

import sys, ctypes as ct
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runtime

runtime.BIN = Path("target/release/fragment")
kernel = ct.CDLL("work/disagree/static.lib").invoke
kernel.argtypes = [ct.c_char_p, ct.c_int, ct.c_int, ct.POINTER(ct.c_int)]
kernel.restype = ct.c_uint64
with runtime.player(sys.argv[1], sys.argv[2]) as (act, _, exp):
    pairs = []
    for record in exp["fragment"]:
        assert record["body"] == [
            "safe_landing",
            "sole_demand",
            "unanswered",
            "double_finish",
        ]
        pairs.extend(record["offset"])
    coded = (ct.c_int * len(pairs))(*pairs)
    assert len(pairs) <= 128
    for line in sys.stdin:
        p = line.strip()
        a = act(p, None)
        legal = [
            m
            for m in (3, 2, 4, 1, 5, 0, 6)
            if kernel(p.encode(), m, len(pairs) // 2, coded)
        ]
        print(a if not legal or a in legal else legal[0])

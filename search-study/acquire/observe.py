"""Compute only local inputs and pre-existing proposals."""

from common_acq import previous

twin = previous()
from judge import payload, model  # noqa: E402
from queries import pairs, Address, from_batch  # noqa: E402
import numpy as np  # noqa: E402


def inputs(boards, k):
    b = Address(k, boards)
    q = from_batch(b)
    cfg = model("mixed", k)
    margin = payload(q, cfg, 0) - cfg["packs"][0]["cut"]
    ab = pairs(b)
    lead = ab[np.arange(len(boards)), (margin > 0).astype(int)]
    r = b.group
    best = np.arange(len(r)) == lead[r]
    first = np.arange(len(r)) == ab[r, 0]
    second = np.arange(len(r)) == ab[r, 1]
    flags = (b.field[r] >> b.moves[:, None].astype(np.uint64) & 1).astype(bool)
    flags = np.column_stack(
        (
            flags,
            b.z == np.maximum.reduceat(b.z, b.starts, axis=0)[r],
            first,
            second,
            best,
        )
    )
    x = np.column_stack((b.z, b.base, best, first, second, best * abs(margin[r])))
    assert x.shape[1] == 11 and flags.shape[1] == 263
    return dict(x=x, f=flags, m=b.moves, r=r, lead=lead)


def chunks(boards, k):
    for i in range(0, len(boards), 256):
        yield inputs(boards[i : i + 256], k)

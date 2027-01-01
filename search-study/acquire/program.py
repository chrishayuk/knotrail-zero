"""Pure executable layer. All decisions are stateless and search free."""

import numpy as np


def pick(r, score):
    starts = np.r_[0, 1 + np.flatnonzero(np.diff(r))]
    winners = score == np.maximum.reduceat(score, starts)[r]
    return np.minimum.reduceat(np.where(winners, np.arange(len(r)), len(r)), starts)


def evaluate(b, program, remove=None):
    if program is None:
        return b["x"][:, 7]
    s = b["x"] @ np.array(program["head"])
    flags = list(b["f"].T)
    for i, (a, c, neg, w, depth) in enumerate(program["terms"]):
        lit = flags[a]
        if c >= 0:
            lit = lit & (flags[c] ^ neg)
        if (
            remove == "nested"
            and depth > 1
            or remove == "products"
            and depth
            or remove == i
        ):
            lit = np.zeros_like(lit)
        flags.append(lit)
        s += lit * w
    return s


def segment(b, selector):
    row = b["r"]
    mask = selector[row]
    remap = np.cumsum(selector) - 1
    return dict(
        x=b["x"][mask], f=b["f"][mask], r=remap[row[mask]], count=b["count"][mask]
    )

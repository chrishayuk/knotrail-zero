"""Are partial preferences present in actual Direct scores on independent roots?"""

from investigate import bits, unresolved, static, lab
import numpy as np


def audit(b, keep, exact):
    x = b.value[keep]
    legal = b.legal[keep]
    correct = exact[keep, :, None] > exact[keep, None, :]
    orders = {}
    for line in (lab / "order.txt").read_text().splitlines():
        name, *raw = line.split()
        assert len(raw) == len(b.s)
        data = np.asarray([int(h, 16) for h in raw], np.uint64)[keep]
        orders[name] = (data[:, None, None] & bits) != 0
    assert len(orders) == 25
    base = orders["direct"]
    rows = []
    binary = static(x, legal, "binary")
    for method in ("supported", "challenge"):
        rel = static(x, legal, method)
        unknown = unresolved(rel, legal)
        split = rel & (unknown @ unknown)
        for group, mask in [
            ("all", rel),
            ("open", split),
            ("outside_binary", split & ~binary),
        ]:
            target = mask & correct
            for name, actual in orders.items():
                rows.append(
                    [
                        method,
                        group,
                        name,
                        int(target.sum()),
                        int((target & actual).sum()),
                        int((target & actual & ~base).sum()),
                        int((target & base & ~actual).sum()),
                    ]
                )
    return rows

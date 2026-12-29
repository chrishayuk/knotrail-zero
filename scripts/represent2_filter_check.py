"""Post-hoc checks for the two-ply prefix in filter mode only."""

import json
from pathlib import Path
from itertools import product
from represent2_certificate import safe_rules, geometry, paths, histogram
from represent2_depth import root
from represent2_scores import table
from represent_models import check


def audit():
    for k in ("filter", "players", "coverage", "horizon"):
        check(root / (k + ".sha256"))
    spec = json.loads((root / "filter.json").read_text())
    rows = []
    for k, (file, shape, p, mode) in spec.items():
        masks = b"".join(int(m, 16).to_bytes(8, "little") for m in shape.split("/"))
        expected = paths()
        assert set(map(tuple, geometry(masks))) == expected
        predicates = [
            tuple(map(int, r.split())) for r in Path(p).read_text().splitlines()
        ]
        interpretation = safe_rules("spread", predicates)
        if mode == "plain":
            interpretation = "unchanged"
        if len(predicates) == 3:
            assert safe_rules("spread", predicates[:2]) == "finish_then_prevent"
            assert interpretation == "unclassified"
            address, accepted = predicates[-1]
            t, near = divmod(address - 98, 9)
            dy, dx = divmod(near, 3)
            assert (dx - 1, dy - 1) == (0, 1)
            assert histogram(4)[t] == (0, 3, 0)
            assert accepted == 1
            if mode == "filter":
                interpretation = "exclude_exposed_reply"
        rows.append([k, mode, len(predicates), interpretation])
    # Exhaust local occupancy with a newly legal singleton and the three other
    # possible members. A different landing cannot appear in an unchanged column.
    n = 0
    for edge in expected:
        for point in edge:
            if point < 7:
                continue
            for roles in product(range(4), repeat=3):
                # Above a legal landing the distinguished cell is unoccupied
                # and not yet legal. A member directly below is also vacant.
                others = sorted(set(edge) - {point})
                if any(j == point - 7 and roles[i] != 1 for i, j in enumerate(others)):
                    continue
                hit = roles.count(3) == 3 and 1 not in roles
                after = all(r == 3 for r in roles)
                assert hit == after
                n += 1
    print("checked", n, "local newly reachable configurations")
    table("filter-certificate", "entry mode loaded_rules prefix", rows)


if __name__ == "__main__":
    audit()

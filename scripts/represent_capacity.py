"""Constructive, simultaneous lower bounds for the fixed fitted scores."""

import subprocess
from represent_models import arms, curves, interventions, command, check
from represent_data import root
from represent_structure import table

if __name__ == "__main__":
    check(root / "tables.sha256")
    rows = []
    for name in [*arms, "short", *curves, *interventions]:
        n, ok, strict, all_best, both = map(
            int,
            subprocess.check_output(command(name, "capacity"), text=True)
            .strip()
            .split(","),
        )
        assert all_best <= strict <= ok <= n and n % 2 == 0 and 2 * both <= ok
        rows.append(
            [
                name,
                n,
                ok,
                strict,
                all_best,
                both,
                round(100 * ok / n, 4),
                round(200 * both / n, 4),
            ]
        )
    table(
        "capacity",
        "name occurrences optimal strict_optimal strict_set both_orientations pct both_pct",
        rows,
    )

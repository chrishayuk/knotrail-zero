"""Solve only after gameplay. Distinct players can visit different positions."""

from common import read, cached, out, table
from diagnose import states
from learn import names
from collections import Counter, defaultdict
import sys


def main(batch):
    totals = defaultdict(Counter)
    cases = []
    for k in range(3):
        played = {}
        for line in read(out / f"{batch}-{k}.gz"):
            j, a, seat, z, path, *_ = line.split()
            played[int(j), int(a), int(seat)] = states(path, int(seat))
        # For a win after a decision, the next decision has to be winning.
        # If the previous move had no alternatives we propagate value backwards.
        boards = sorted(
            {
                (x, y)
                for r, _ in played.values()
                for t, us, x, y, ms, a in r
                if len(ms) > 1
            }
        )
        raw = "".join(f"{x} {y}\n" for x, y in boards).encode()
        results = {}
        for key, line in zip(
            boards, cached(f"{batch}-wdl-{k}.gz", "inspect", k, raw), strict=True
        ):
            nums = list(map(int, line.split()))
            results[key] = dict(zip(nums[::2], nums[1::2]))
        for (j, arm, seat), (turns, v) in played.items():
            rev = []
            for t, us, x, y, ms, a in reversed(turns):
                vals = results[x, y] if len(ms) > 1 else {a: -v}
                v = max(vals.values())
                rev.append((t, us, len(ms), v, vals[a]))
            rows = list(reversed(rev))
            own = [r for r in rows if r[1]]
            eligible = abandon = 0
            for prev, last in zip(own, own[1:]):
                if prev[-1] == 1:
                    assert last[3] == 1 and prev[0] + 2 == last[0]
                    eligible += 1
                    abandon += int(last[4] != 1)
            critical = sum(
                1
                for t, us, x, y, ms, a in turns
                if us and len(ms) > 1 and len(set(results[x, y].values())) > 1
            )
            wrong = sum(int(r[3] != r[4]) for r in own)
            assert wrong <= critical
            totals[arm].update(
                games=1,
                eligible=eligible,
                abandoned=abandon,
                affected=int(abandon > 0),
                critical=critical,
                errors=wrong,
            )
            cases.append([k, j, seat, arm, eligible, abandon, critical, wrong])
        print(batch, k, "audited", flush=True)
    rows = []
    for arm, c in sorted(totals.items()):
        rows.append(
            [
                (names + ["plan"])[arm],
                c["games"],
                c["eligible"],
                c["abandoned"],
                100 * c["abandoned"] / c["eligible"],
                c["affected"],
                c["critical"],
                c["errors"],
            ]
        )
    table(
        batch + "-cases.csv",
        "k j seat arm opportunities abandoned consequential errors",
        cases,
    )
    table(
        batch + "-rates.csv",
        "arm games opportunities abandoned pct affected consequential errors",
        rows,
    )


if __name__ == "__main__":
    main(sys.argv[1])

"""Single-threaded CPU and score preservation. No changes to fitted weights."""

import json
from statistics import median
from subprocess import check_output

from represent_models import check
from represent2_depth import lab, root
from represent2_scores import table


def run():
    check(root / "players.sha256")
    check(root / "examination.sha256")
    spec = json.loads((root / "roster.json").read_text())["spec"]
    training = [r.split()[1] for r in (lab / "examples.txt").read_text().splitlines()]
    starts = training[::29][:2048]
    exam = [r.split()[-1] for r in (lab / "fresh.txt").read_text().splitlines()]
    states = "\n".join(starts + training + exam) + "\n"
    timings, summary = [], []
    for name in (
        "primary",
        "ungated",
        "matched-0",
        "rule",
        "mixed",
        "spread",
        "thin",
        "raw",
    ):
        file, mode, *rules = spec[name]
        assert mode == "share"
        log = check_output(
            ["target/release/examples/relations_schedule", "check", file, *rules],
            text=True,
            input=states,
        )
        head, *times = log.splitlines()
        n, early, was, now, used = map(int, head.split())
        assert n == len(starts) + len(training) + len(exam) and now <= was
        rows = [list(map(float, row.split())) for row in times]
        assert len(rows) == 10
        for i, (a, b) in enumerate(rows):
            timings.append([name, i, "old" if i % 2 == 0 else "new", a, b])
        left, right = zip(*rows)
        gain = [100 * (1 - b / a) for a, b in rows]
        row = [
            name,
            n,
            n * 7,
            early,
            was,
            now,
            used,
            median(left),
            median(right),
            median(gain),
            min(gain),
            max(gain),
        ]
        print(*row, flush=True)
        summary.append(row)
    table(
        "schedule",
        "name cases equal_scores early_returns old_fields shared_fields plan_payload old_us new_us median_saving_pct min_pct max_pct",
        summary,
    )
    table("schedule-timing", "name pass first old_us new_us", timings)


if __name__ == "__main__":
    run()

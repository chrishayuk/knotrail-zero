"""Low-priority single-threaded elapsed and process CPU measurements in the same loop."""

from shared_v import res, work, table
from matches import openings, state, replay
from external import position
from fast import export
from catalog import setup
from pathlib import Path
import gzip
import json
import subprocess
import sys
import numpy as np

roster = [
    (0, "parent"),
    (1, "ordinary"),
    (2, "repeat"),
    (3, "review"),
    (4, "witness"),
    (5, "promote"),
    (63, "chain"),
    (67, "start"),
    (67, "offline"),
    (67, "later"),
]


def run():
    # Reuse the original championship's macOS CPU clock for comparable units.
    root = work / "player"
    old = Path("search-study/twin/othello.rs").read_text()
    clock = old[old.index("fn cpu()") : old.index("fn ab(")]
    code = (
        (root / "main.rs")
        .read_text()
        .replace(
            "let t = std::time::Instant::now();",
            "let start=cpu();let t=std::time::Instant::now();",
        )
        .replace(
            'print!("{} ", t.elapsed().as_nanos());',
            'let elapsed=t.elapsed().as_nanos(); let used=cpu()-start; print!("{} {} ",used,elapsed);',
        )
    )
    (root / "bench.rs").write_text(code + "\n" + clock)
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            "-C",
            "codegen-units=1",
            "bench.rs",
            "-o",
            "bench",
        ],
        check=True,
        cwd=root,
    )
    roots = [state(replay(8, p)[0], 1) for p in openings()]
    late = [
        position(line.split()[0]) for line in gzip.open(res / "solved-random.gz", "rt")
    ][:256]
    out = []
    for k in range(3):
        models = setup(k)
        models.update(json.loads((res / f"learning-{k}.json").read_text()))
        models.update(json.loads((res / f"resumed-{k}.json").read_text()))
        export(k, models, "cost", roster)
        for tag, frames in [("opening", roots), ("six", late)]:
            reps = 40
            samples = "".join(f"{a} {b} {reps}\n" for a, b in frames)
            results = subprocess.check_output(
                [root / "bench", "cost", str(k), "cost"], input=samples, text=True
            )
            data = (
                np.fromstring(results, sep=" ").reshape(len(frames), len(roster), 2)
                / reps
            )
            for j, (_, arm) in enumerate(roster):
                cpu = data[:, j, 0]
                elapsed = data[:, j, 1] / 1000
                out.append(
                    [
                        k,
                        tag,
                        arm,
                        len(frames),
                        reps,
                        len(models.get(arm, [])),
                        *np.round(
                            [
                                cpu.mean(),
                                np.median(cpu),
                                np.quantile(cpu, 0.95),
                                np.median(elapsed),
                            ],
                            4,
                        ),
                    ]
                )
        print(k, flush=True)
    table(
        "cpu.csv" if "archive" in sys.argv else "cpu-recheck.csv",
        "stream phase arm positions repetitions terms mean_us median_us p95_us elapsed_median_us",
        out,
    )


if __name__ == "__main__":
    run()

"""Validate compact execution, including all scores before tie-breaking."""

import csv
import subprocess
import numpy as np
from represent2_depth import root, lab
from represent2_scores import table, development
from represent2_mine import exe


def measure(source):
    examples = [
        r.split()[1] for r in (lab / "examples.txt").read_text().splitlines()[::41]
    ]
    panel = development()
    lines = [s for s, _ in panel] + examples
    truth = np.array([list(y) for _, y in panel]) == "1"
    out = []
    for row in csv.DictReader((root / f"{source}.csv").open()):
        name = row["file"]
        for i, ext in enumerate(["", ".packed", ".q8"]):
            cmd = [exe, "scores", str(lab / (name + ext)), "share"]
            p = subprocess.run(
                cmd,
                input="\n".join(lines) + "\n",
                capture_output=True,
                check=True,
                text=True,
            )
            scores = np.fromstring(p.stdout, sep=" ", dtype="f").reshape(len(lines), 7)
            chosen = scores.argmax(1)
            if i == 0:
                ref = scores
            if i == 1:
                assert np.array_equal(scores.view("<u4"), ref.view("<u4"))
            correct = int(truth[np.arange(len(truth)), chosen[: len(truth)]].sum())
            cmd[1] = "cost"
            times = list(
                map(
                    float,
                    subprocess.check_output(
                        cmd, input="\n".join(examples) + "\n", text=True
                    ).split(),
                )
            )
            out.append(
                [
                    name,
                    ["dense", "packed", "q8"][i],
                    (lab / (name + ext)).stat().st_size,
                    len(lines),
                    int((chosen != ref.argmax(1)).sum()),
                    correct,
                    len(truth),
                    round(100 * correct / len(truth), 4),
                    np.median(times),
                    min(times),
                    max(times),
                ]
            )
        print(name, out[-3][-4:], out[-2][-4:], out[-1][-4:], flush=True)
    table(
        source + "-test",
        "file format bytes boards changed dev_optimal n pct median_us min_us max_us",
        out,
    )


if __name__ == "__main__":
    measure("packing")

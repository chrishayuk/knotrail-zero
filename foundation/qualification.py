"""Qualify fixed profiles with Learn. One observation is one two-seat opening."""

import json
from pathlib import Path
from statistics import mean, stdev
import subprocess

results = Path("foundation/results")


def differences(left, right):
    assert len(left) == len(right) == 64
    # Signed outcomes sum to twice the points in excess of one point per pair.
    rows = [[[f"start-{i}", v] for i, v in enumerate(side)] for side in [left, right]]
    q = json.loads(
        subprocess.check_output(
            ["target/debug/examples/foundation", "qualify"],
            text=True,
            input=json.dumps(rows),
        )
    )
    delta = [25 * (b - a) for a, b in zip(left, right, strict=True)]
    assert mean(delta) == 25 * q["net"] / 64
    return dict(paired=q, mean_pp=mean(delta), half_width_pp=1.99834 * stdev(delta) / 8)


def audit():
    data = json.loads((results / "games.json").read_text())
    expected = json.loads((results / "baseline.json").read_text())["othello"]
    openings = None
    panels = {"parity": [0] * 64}
    summary = {}
    for role, arm in data.items():
        prefix = [
            bytes.fromhex(record)[: 8 + 8 * ((i // 2) % 2)]
            for i, record in enumerate(arm["games"])
        ]
        assert prefix[::2] == prefix[1::2] and len(set(prefix)) == 64
        if openings is not None:
            assert prefix == openings
        openings = prefix
        r = arm["results"]
        assert [r.count(x) for x in (1, 0, -1)] == expected[role]["wdl"]
        panels[role] = [a + b for a, b in zip(r[::2], r[1::2], strict=True)]
        score = differences(panels["parity"], panels[role])
        assert (50 + score["mean_pp"]) / 100 == expected[role]["score"]
        summary[role + " vs even"] = score
    for a, b in [("direct", "guided"), ("direct", "champion"), ("guided", "champion")]:
        summary[f"{b} minus {a}"] = differences(panels[a], panels[b])
    return summary


if __name__ == "__main__":
    text = json.dumps(audit(), indent=2, sort_keys=True) + "\n"
    (Path("work") / "qualification.json").write_text(text)
    if (results / "qualification.json").exists():
        assert (results / "qualification.json").read_text() == text
    print(text)

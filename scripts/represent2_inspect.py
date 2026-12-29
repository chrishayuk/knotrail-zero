"""Build an offline inspector from the frozen primary and real decision traces."""

import csv
import json
from pathlib import Path

import numpy as np

from privileged_data import save
from represent2_replay import Replay, reference
from represent2_depth import lab, root
from represent_models import check


def proof(model):
    return {
        s: path
        for _, s, _, _, path in map(
            str.split, (lab / f"verify-{model}.txt").read_text().splitlines()
        )
    }


def frame(player, line):
    raw, final, gate = player.apply([line])
    a, b = int(raw[0].argmax()), int(final[0].argmax())
    hits = []
    board = [0] * 42
    heights = [0] * 7
    for j, x in enumerate(map(int, line)):
        board[7 * heights[x] + x] = 1 + (len(line) - j) % 2
        heights[x] += 1
    rows = [b + 7 * heights[b]]
    if gate[0]:
        for edge in player.edges.tolist():
            if rows[0] in edge and all(
                board[j] == int(gate[0]) for j in edge if j != rows[0]
            ):
                hits.append(edge)
        assert hits
    return dict(
        board=board,
        before=a,
        after=b,
        gate=int(gate[0]),
        groups=hits,
        landing=rows[0],
        path=line,
        scores=[round(float(z), 4) if np.isfinite(z) else None for z in raw[0]],
    )


def examples(player):
    ungated, primary = proof("ungated"), proof("primary")
    choices = []
    for s, path in ungated.items():
        if primary[s] != "-" or path == "-":
            continue
        steps = []
        for k in range(len(s), len(path), 2):
            record = frame(player, path[:k])
            assert record["before"] == int(path[k])
            steps.append(record)
            if record["before"] != record["after"]:
                break
        assert steps[-1]["before"] != steps[-1]["after"]
        choices.append((steps, path))
    assert len(choices) == 62 and sum(len(a) > 1 for a, _ in choices) == 59
    responses = {}
    for typ in (1, 2):
        options = [(a, b) for a, b in choices if a[-1]["gate"] == typ]
        if options:
            example, p = max(options, key=lambda ab: len(ab[0]))
            responses[typ] = dict(steps=example, counter=p)
    data = []
    for typ in (1, 2):
        kind = "Finish" if typ == 1 else "Prevent"
        if typ in responses:
            data.append(dict(kind=kind, source="proof", **responses[typ]))
        states = dict(map(str.split, (lab / "outcomes.txt").read_text().splitlines()))
        for s, k, b, a in map(
            str.split, (root / "replay.txt").read_text().splitlines()
        ):
            if int(k) != typ or a == b or states[s][int(b)] == states[s][int(a)]:
                continue
            entry = frame(player, s)
            assert (entry["before"], entry["after"]) == (int(b), int(a))
            data.append(
                dict(kind=kind, source="exact", steps=[entry], outcomes=states[s])
            )
            break
    data.sort(key=lambda v: v["source"] != "proof")
    lines = [s["path"] for a in data for s in a["steps"]]
    for spec in [player.spec, player.spec[:2]]:
        expected = reference(spec, lines)
        assert np.array_equal(
            expected.view("<u4"), player.apply(lines)[int(len(spec) == 3)].view("<u4")
        )
    return data


def make():
    check(root / "players.sha256")
    player = Replay(json.loads((root / "roster.json").read_text())["spec"]["primary"])
    traces = examples(player)
    print([(k["kind"], k["source"], len(k["steps"])) for k in traces])

    def csv_rows(n):
        return list(csv.DictReader((root / f"{n}.csv").open()))

    results = {
        k: csv_rows(k)
        for k in [
            "impact",
            "learning",
            "sequence",
            "discovery",
            "block-summary",
            "games",
        ]
    }
    result = json.dumps(
        dict(traces=traces, **results), allow_nan=False, separators=(",", ":")
    )
    template = Path("scripts/represent2_inspect.html").read_text()
    assert template.count("@@DATA@@") == 1
    save(root / "inspect.html", template.replace("@@DATA@@", result))


if __name__ == "__main__":
    make()

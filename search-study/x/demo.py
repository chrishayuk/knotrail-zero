"""An inspectable example of unchanged totals hiding complete-strategy turnover."""

import json
from pathlib import Path
from inputs import out, read, apply, board

path = Path(__file__).resolve().parent
proof = read(out / "defences.gz")[0]
assert (proof["h"], proof["j"]) == (0, 9)
details = read(out / "trajectories.gz")[0]
last = details["paths"]["defer"][-1]
assert len(details["original"]) == last["total"] == 189
assert len(last["new"]) == len(last["lost"]) == 7
examples = []
for i in last["lost"] + last["new"]:
    lines = []
    for score, action in proof["roots"][str(i)]:
        b, c = board(read(out / "end.json.gz")[i])
        frames = ["".join(b)]
        for m in action:
            apply(b, c, m)
            c = "B" if c == "W" else "W"
            frames.append("".join(b))
        lines.append(dict(score=score, action=action, frames=frames))
    examples.append(dict(root=i, lines=lines))
data = json.dumps(
    dict(
        examples=examples,
        original=details["original"],
        lost=last["lost"],
        added=last["new"],
    ),
    separators=(",", ":"),
)
page = (path / "replay.template").read_text().replace("EVIDENCE", data)
(path / "Judgement.html").write_text(page)

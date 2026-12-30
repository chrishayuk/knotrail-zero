"""Generate a self-contained player for the retrospective discovery-edge intervention."""

import json
from inspect_case import case
from measure import load, p
from data import freeze


def build():
    examples = [case(0, i) for i in [401, 349, 218]]
    source = load("run-0-source-36.json.gz")[-1]
    work = {m: load(f"run-0-{m}-32.json.gz") for m in ("P", "A")}
    fork = load("edge.json.gz")["0"]
    for m, name in [("P", "vi-retain"), ("A", "vi-cut")]:
        assert [s["digest"] for s in work[m][1:]] == [e[1] for e in fork[name]]
    info = dict(
        boards=examples,
        old=list(dict.fromkeys(f"{a} · {b}" for _, a, b, *_ in source["terms"])),
        work=work,
        fork=fork,
        reopen=load("reopen-0.json"),
    )
    raw = json.dumps(info, separators=(",", ":"))
    assert "</" not in raw
    text = (p / "exhibit.in").read_text().replace("__DATA__", raw)
    freeze(p / "branch.html", text)


if __name__ == "__main__":
    build()

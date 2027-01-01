from shared_v import work, study, res, prev
from train import parameters
import subprocess
import shutil
import json

names = [
    "parent",
    "ordinary",
    "repeat",
    "review",
    "witness",
    "promote",
    "sham",
    "drop305",
    "clear",
    "swap",
    "disable",
    "unmark-old",
]
sources = ["parent", *names[1:7], "review", "review", "review", "promote", "witness"]


def build():
    dest = work / "player"
    dest.mkdir(exist_ok=True)
    for p in (work / "port").glob("*.rs"):
        if p.name != "main.rs":
            shutil.copyfile(p, dest / p.name)
    shutil.copyfile(study / "relations.rs", dest / "relations.rs")
    shutil.copyfile(study / "observer.rs", dest / "observer.rs")
    old = (study.parent / "acquire/graph/facts.rs").read_text()
    methods = (
        old[old.index("const DIR:") : old.index("fn words(")]
        + old[old.index("fn views(") : old.index("fn proposals(")]
    )
    methods = methods.replace("fn orbit(", "pub fn orbit(")
    (dest / "pairs.rs").write_text(
        methods
        + """
pub fn apply(a:u64,b:u64,m:u64,p:&[(usize,usize)])->u64{m|(a&mask(&views(a,b,m),p))|(b&mask(&views(b,a,m),p))}"""
    )
    src = (dest / "channels.rs").read_text()
    entry = src[src.index("fn entry(") :].split("\n}", 1)[0] + "\n}"
    (dest / "main.rs").write_text((study / "live.rs").read_text() + "\n" + entry)
    (work / "legacy.bin").write_bytes(parameters())
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            "-C",
            "codegen-units=1",
            "main.rs",
            "-o",
            "run",
        ],
        cwd=dest,
        check=True,
    )


def export(k, models=None, base="fit", layout=None):
    if models is None:
        models = json.loads((res / f"learning-{k}.json").read_text())
    data = []
    for row in (prev / f"review-{k % 3}-chain.txt").read_text().splitlines():
        t = row.split()
        if t[0] == "trial":
            if int(t[2]) == 0:
                offers = []
            offers.append(list(map(int, t[4:6])))
        elif t[0] == "accept":
            data.append(offers[int(t[2])])
    assert len(data) == 8
    if layout is None:
        layout = list(enumerate(sources))
    for i, key in layout:
        rules = models.get(key, [])
        assert key == "parent" or key in models
        data.extend([[i, len(rules)], *rules])
    (work / f"{base}-{k}.txt").write_text(
        "".join(" ".join(map(str, row)) + "\n" for row in data)
    )


def call(k, op, rows, base="fit"):
    payload = "".join(" ".join(map(str, r)) + "\n" for r in rows)
    return subprocess.check_output(
        [work / "player/run", op, str(k), base], input=payload, text=True
    ).splitlines()


if __name__ == "__main__":
    build()

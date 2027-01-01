"""New legal boards and four rollout streams. No exact outcomes."""

from evidence import read, save
import queries  # noqa: F401
from games import initial
from rounds import state, apply
from compare import options, sym
import random
from pathlib import Path
import shutil
import gzip
import subprocess


def run(boards, seed=684000, filename="visits.gz"):
    scratch = Path("work/inquiry/proxy")
    shutil.copytree("work/address/port", scratch, dirs_exist_ok=True)
    f = scratch / "channels.rs"
    old = 'println!("{}", u.best().0);'
    text = f.read_text()
    assert text.count(old) == 1
    f.write_text(
        text.replace(old, 'for (a,v,_) in u.moves() {print!("{a} {v} ");} println!();')
    )
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-C",
            "codegen-units=1",
            "-O",
            "main.rs",
            "-o",
            "../proxy_check",
        ],
        cwd=scratch,
        check=True,
    )
    ask = "".join(
        f"{x} {y} {seed + s} {i} 512\n"
        for s in range(4)
        for i, (x, y) in enumerate(boards)
    )
    data = subprocess.check_output(
        ["work/inquiry/proxy_check", "engine", "0"], input=ask.encode()
    )
    save(filename, gzip.compress(data, mtime=0))


def parse(name):
    for line in read(name):
        items = list(map(int, line.split()))
        yield dict(zip(items[::2], items[1::2], strict=True))


def roots(seed=684100, count=1024, filename="repeat.txt"):
    rng = random.Random(seed)
    seen = set()
    boards = []
    paths = []
    while len(boards) < count:
        b = initial(8)
        s = 1
        path = []
        while len(b) < 58:
            legal = options(b, s)
            if legal:
                a = rng.choice(legal)
                apply(b, s, a)
            elif options(b, -s):
                a = 64
            else:
                break
            path.append(a)
            s = -s
        if len(b) != 58 or len(options(b, s)) < 2:
            continue
        pos = state(b, s)
        key = sym(*pos)
        if key in seen:
            continue
        seen.add(key)
        boards.append(pos)
        paths.append(bytes(path).hex())
    save(filename, "".join(p + "\n" for p in paths))
    return boards

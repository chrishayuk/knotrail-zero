"""Fit isolated policies and evaluate on development data only."""

from dataclasses import dataclass
import resource
import subprocess
import time
import sys
from represent2_mine import exe
from represent2_scores import development, table
from represent2_audit import select
from represent2_depth import lab
from privileged_data import save, digest


@dataclass(frozen=True)
class Arm:
    kind: str
    seed: int = 306001
    size: int = 256
    order: int = 4
    passes: int = 16
    penalty: float = 1e-5
    random: bool = False
    method: str = "learn"
    n_games: int = 2938
    data: str = "examples"
    geometry: str = "full"

    def command(self, name):
        shapes = (
            sorted(select(self.geometry, self.n_games))
            if self.kind.removeprefix("duel-") not in ["raw", "whole", "abs", "wide"]
            else []
        )
        mask = "/".join(f"{x:x}" for x in shapes) or "-"
        return [
            exe,
            "fit",
            str(lab / (self.data + ".txt")),
            self.kind,
            mask,
            str(self.seed),
            str(self.size),
            str(self.order),
            str(self.passes),
            str(self.penalty),
            "random" if self.random else self.method,
            str(lab / (name + ".diag")),
        ]


def trial(name, command):
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    t = time.monotonic()
    result = subprocess.run(command, capture_output=True, text=True)
    wall = time.monotonic() - t
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    if result.returncode:
        raise RuntimeError(result.stderr)
    save(lab / (name + ".loss"), result.stdout)
    save(lab / (name + ".cmd"), " ".join(command) + "\n" + result.stderr)
    timing = [
        name,
        round(wall, 3),
        round(after.ru_utime - before.ru_utime, 3),
        round(after.ru_stime - before.ru_stime, 3),
        after.ru_maxrss,
    ]
    (lab / (name + ".time")).write_text(",".join(map(str, timing)) + "\n")
    print(*timing, flush=True)


def moves(command, panel):
    result = subprocess.run(
        command,
        input="".join(s + "\n" for s, _ in panel),
        text=True,
        capture_output=True,
        check=True,
    )
    acts = list(map(int, result.stdout.split()))
    assert len(acts) == len(panel)
    ok = 0
    for a, (_, m) in zip(acts, panel):
        assert m[a] != "X"
        ok += int(m[a] == "1")
    return ok


def measure(name, panel):
    out = []
    for ext in (".initial", ""):
        path = lab / (name + ".diag" + ext)
        for mode in ("single", "share"):
            count = moves([exe, "play", str(path), mode], panel)
            out.append(
                [
                    name,
                    "initial" if ext else "refit",
                    mode,
                    count,
                    len(panel),
                    round(100 * count / len(panel), 4),
                    path.stat().st_size,
                    digest(path),
                ]
            )
    print(name, [r[5] for r in out], flush=True)
    return out


arms = {
    k: Arm(k)
    for k in [
        "center",
        "spread",
        "raw",
        "contest",
        "pool",
        "independent",
        "shuffled",
        "noise",
        "whole",
        "wide",
        "abs",
        "extended",
    ]
}
arms.update(
    {
        "random-raw": Arm("raw", random=True),
        "random-spread": Arm("spread", random=True),
        "pair": Arm("spread", size=4096, order=2, passes=1),
        "triplet": Arm("spread", size=1024, order=3, passes=4),
        "five": Arm("spread", size=64, order=5, passes=64),
    }
)
arms.update({k: Arm(k) for k in ("links", "joins", "mixed")})
arms.update(
    {
        "tree-raw": Arm("raw", method="tree", order=8),
        "tree-center": Arm("center", method="tree", order=8),
        "tree-contest": Arm("contest", method="tree", order=8),
        "tree-mixed": Arm("mixed", method="tree", order=8),
        "list-center": Arm("center", method="list", order=10),
        "pair-256": Arm("spread", order=2),
        "triple-256": Arm("spread", order=3),
        "single": Arm("spread", order=1),
        "five-256": Arm("spread", order=5),
        "six-256": Arm("spread", order=6),
    }
)
arms.update({k: Arm(k) for k in ("duel-raw", "duel-center", "duel-links")})
arms.update(
    {
        "mixed-six": Arm("mixed", order=6),
        "contest-six": Arm("contest", order=6),
        "raw-six": Arm("raw", order=6),
        "six-16": Arm("spread", size=16, order=6, passes=32),
        "five-64": Arm("spread", size=64, order=5, passes=32),
        "raw-six-b": Arm("raw", order=6, seed=307033),
        "spread-six-b": Arm("spread", order=6, seed=307033),
    }
)
runs = {
    "larger": [
        "raw-six",
        "contest-six",
        "mixed-six",
        "six-16",
        "five-64",
        "raw-six-b",
        "spread-six-b",
    ],
    "duels": ["duel-raw", "duel-center", "duel-links"],
    "linked": ["links", "joins", "mixed"],
    "condition": [
        "tree-center",
        "tree-raw",
        "tree-contest",
        "tree-mixed",
        "list-center",
    ],
    "arity": ["single", "pair-256", "triple-256", "five-256", "six-256"],
    "first": [
        "center",
        "spread",
        "raw",
        "contest",
        "pool",
        "independent",
        "shuffled",
        "noise",
    ],
    "spatial": ["whole", "wide", "abs", "extended", "random-raw", "random-spread"],
    "orders": ["triplet", "five", "pair"],
}


def batch(group, items):
    dev = development()
    data = []
    for name, arm in items.items():
        cmd = arm.command(name)
        if not (lab / (name + ".diag")).exists():
            trial(name, cmd)
        assert (lab / (name + ".cmd")).read_text().splitlines()[0] == " ".join(cmd)
        data.extend(measure(name, dev))
    table(group, "name fit scoring optimal n pct bytes sha256", data)


if __name__ == "__main__":
    for group in sys.argv[1:]:
        batch(group, {k: arms[k] for k in runs[group]})

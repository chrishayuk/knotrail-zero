"""From each isolated first-rejection repository regenerate both later subtrees."""

from pathlib import Path
import gzip
import json
import shutil
import subprocess
import tempfile

here = Path(__file__).resolve().parent
res = here / "results"
binary = here.parents[1] / "work/consume/learn"


def check(k):
    lesson = gzip.decompress((res / f"pause-{k}.sqlite.gz").read_bytes())
    for i, name in enumerate(["library", "atomic"]):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            shutil.copy2(binary, p / "learn")
            (p / "db").write_bytes(lesson)

            def run(op, *args):
                return subprocess.check_output(
                    [p / "learn", op, "db", "main", *args], cwd=p, text=True
                )

            offer = run("use-menu", name)
            trace = offer + run("use-step", "2") + run("use-step", "4")
            terms = [list(map(int, s.split())) for s in run("use-show").splitlines()]
        log = (res / f"induced-{k}.txt").read_text().splitlines()
        idx = [j for j, s in enumerate(log) if s.startswith("menu ")][i]
        assert trace.splitlines() == log[idx : idx + 31]
        assert terms == json.loads((res / f"induced-{k}.json").read_text())[name]
        print(k, name, len(terms), trace.splitlines()[-1].split()[-1], flush=True)


if __name__ == "__main__":
    for k in range(3):
        check(k)

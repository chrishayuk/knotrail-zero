"""New seed of the original matched-evidence control. Isolated from Zero."""

from pathlib import Path
from shutil import copyfile
import sys
import represent_control as control
from represent_models import check

lab = Path("work/represent2")
seed = 307011


def setup():
    check(Path("results/represent/examples.sha256"))
    lab.mkdir(exist_ok=True)
    source = Path("work/represent/examples.txt")
    example = lab / "examples.txt"
    if not example.exists():
        copyfile(source, example)
    assert example.read_bytes() == source.read_bytes()
    control.lab = lab
    control.seeds = (seed,)


if __name__ == "__main__":
    assert sys.argv[1:] == ["fit"]
    setup()
    control.fit(seed)

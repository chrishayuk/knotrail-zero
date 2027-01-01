from pathlib import Path
import sys

sys.path.insert(0, "foundation/tactics")
from taclib import *

Q = Path("foundation/quiet")
X = Path("work/quiet")
D = Q / "results"


def put(k, x):
    write(D / f"{k}.gz", x)


def getq(k):
    return read(D / f"{k}.gz")

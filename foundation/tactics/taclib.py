from pathlib import Path
import sys

sys.path.insert(0, "foundation/disagree")
from common4 import *
from collections import Counter, defaultdict

P = Path("foundation/tactics")
W = Path("work/tactics")
R3 = P / "results"


def bank(s):
    return read(R3 / (str(s) + ".gz"))


def save3(s, a):
    write(R3 / (str(s) + ".gz"), a)


def basepin():
    return (V / "pin").read_text()


def normal(s):
    z = tuple(int(c) - int(s[0]) for c in s)
    return min(z, tuple(-x for x in z))


def tapes(h):
    return [p for wave in read(L / f"tape{h}.gz") for p, *_ in wave]


binary = Path("target/release/tactical")


def op(cmd, db, pin="", data=None):
    return json.loads(
        subprocess.check_output(
            [binary, cmd, db, pin], input=json.dumps(data), text=True
        )
    )


def graph(h):
    db = W / f"{h}.db"
    rec = bank("pin" + str(h))
    e = op("export", db, rec["pin"])
    assert (
        e["manifest"] == digest(rec["manifest"])
        and digest(e["tactical"]) == rec["rules"]
    )
    return db, rec["pin"], e

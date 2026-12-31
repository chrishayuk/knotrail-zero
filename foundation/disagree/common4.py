import tempfile
import sys
from pathlib import Path

A = Path("foundation/disagree")
J = Path("work/disagree")
L = A / "results"
sys.path.insert(0, "foundation/teachers")
from shared import *
from install import fallback, hashfile
from migrate import reference, xrow
from distil import mask
from contextlib import ExitStack
import time, resource

blocked = set(read(L / "excluded.json"))
arms = ["uniform", "disagree", "pair", "margin", "shared", "expanded", "iter"]


def path(h, tag):
    return J / f"{tag}{h}.db"


def openfit(h, tag):
    return player(path(h, tag), read(L / f"{tag}{h}.gz")["pin"])


def prefix(h):
    rec = read(O / f"graphs{h}.gz")["deep"]
    old = call("export", H / f"deep{h}.db", rec["pin"])["models"]["old"]
    assert hashlib.sha256(old.encode()).hexdigest() == rec["manifest"]["trees"]
    return "\n".join(old.splitlines()[:189]) + "\n"


def install(h, tag, rules, origins, proof):
    parents = [read(O / f"graphs{i}.gz")["deep"]["pin"] for i in range(6)]
    manifest = dict(
        h=h,
        tag=tag,
        proof=proof,
        parents=parents,
        model=hashlib.sha256(rules.encode()).hexdigest(),
        sources=sorted(set(map(str, origins))),
    )
    data = dict(
        tables=fallback(),
        plan=plan(0, "old"),
        models={"old": rules},
        manifest=digest(manifest),
        sources=parents + manifest["sources"] + [digest(proof)],
        checks=[],
    )
    db = path(h, tag)
    log = L / f"{tag}{h}.gz"
    if not db.exists():
        with tempfile.TemporaryDirectory(dir=J) as tmp:
            pending = Path(tmp) / "new"
            pin = subprocess.check_output(
                [BIN, "install", pending], input=json.dumps(data), text=True
            ).strip()
            pending.replace(db)
    else:
        pin = read(log)["pin"]
    exp = call("export", db, pin)
    assert (
        exp["manifest"] == data["manifest"]
        and exp["models"] == data["models"]
        and exp["plan"] == data["plan"]
    )
    probes = [xrow("13203102", i, int(rules[0])) for i in range(7)]
    rows = call("walk", db, pin, [dict(name="old", x=x) for x in probes])
    assert [row["values"] for row in rows] == [reference(rules, x) for x in probes]
    write(
        log,
        dict(pin=pin, manifest=manifest, counts=exp["counts"], size=db.stat().st_size),
    )


def cpu():
    return sum(
        u.ru_utime + u.ru_stime
        for u in (
            resource.getrusage(resource.RUSAGE_SELF),
            resource.getrusage(resource.RUSAGE_CHILDREN),
        )
    )

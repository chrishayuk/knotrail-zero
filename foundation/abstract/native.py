import archive as ar
from qbase import *
from bindings import Matcher, decide, continue_plan

exe = Path("target/release/roles")
folder = Path("work/abstract")


def command(cmd, db, pin, data=None):
    return json.loads(
        subprocess.check_output([exe, cmd, db, pin], input=json.dumps(data), text=True)
    )


def install(h):
    c = ar.read(f"joined{h}")
    source = call("export", V / "museum", basepin())
    origin = getq(f"graph{h}")["pin"]
    manifest = dict(
        anchor=basepin(),
        h=h,
        proof=digest(getq(f"proof{h}")),
        origin=origin,
        learn=ar.read("learn")["pin"],
        structure=digest(c),
        code=[
            hashfile(ar.here / name)
            for name in [
                "program.rs",
                "build.py",
                "bindings.py",
                "relations.cpp",
                "induce.py",
                "import_learn.py",
            ]
        ],
    )
    material = dict(
        tables=fallback(),
        plan=source["plan"],
        models=source["models"],
        manifest=digest(manifest),
        sources=[basepin(), origin, manifest["proof"], manifest["learn"]]
        + sorted(set(str(group(p[:6])) for p in tapes(h))),
        checks=[],
        **c,
    )
    db = folder / f"{h}.db"
    pin = (
        subprocess.check_output(
            [exe, "install", db], input=json.dumps(material), text=True
        ).strip()
        if not db.exists()
        else ar.read(f"graph{h}")["pin"]
    )
    e = command("export", db, pin)
    assert e["models"] == source["models"] and e["manifest"] == digest(manifest)
    edges = e["roles"].pop("edges")
    assert e["roles"] == c and all(edges)
    ar.record(
        f"graph{h}", dict(pin=pin, manifest=manifest, edges=edges, counts=e["counts"])
    )
    print(h, len(Matcher(c).rows), e["counts"], flush=True)


if __name__ == "__main__":
    for h in range(6):
        install(h)

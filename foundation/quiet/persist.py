from qbase import *

exe = Path("target/release/quiet")


def command(cmd, db, pin, data=None):
    return json.loads(
        subprocess.check_output([exe, cmd, db, pin], input=json.dumps(data), text=True)
    )


def install(h):
    c = getq(f"compiled{h}")
    source = call("export", V / "museum", basepin())
    manifest = dict(
        anchor=basepin(),
        h=h,
        proof=digest(getq(f"proof{h}")),
        origin=digest(read(L / f"tape{h}.gz")),
        structure=digest(c),
        code=[
            hashfile(Q / name)
            for name in [
                "mine.cpp",
                "bounded.h",
                "collect.py",
                "specialise.py",
                "program.rs",
                "build.py",
                "play.py",
            ]
        ],
    )
    material = dict(
        tables=fallback(),
        plan=source["plan"],
        models=source["models"],
        manifest=digest(manifest),
        sources=[basepin(), manifest["origin"], manifest["proof"]]
        + sorted(set(str(group(p[:6])) for p in tapes(h))),
        checks=[],
        **c,
    )
    db = X / f"{h}.db"
    if db.exists():
        pin = getq(f"graph{h}")["pin"]
    else:
        pin = subprocess.check_output(
            [exe, "install", db], input=json.dumps(material), text=True
        ).strip()
    e = command("export", db, pin)
    assert e["models"] == source["models"] and e["manifest"] == digest(manifest)
    edges = e["quiet"].pop("edges")
    assert e["quiet"] == c
    put(f"graph{h}", dict(pin=pin, manifest=manifest, edges=edges, counts=e["counts"]))
    print(h, e["counts"], flush=True)


if __name__ == "__main__":
    for h in range(6):
        install(h)

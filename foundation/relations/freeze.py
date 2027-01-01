import base as lab
import native
from native import *
import base as lab

native.exe = exe = Path("target/release/relation")
folder = Path("work/relations")


def install(h):
    c = dict(
        **lab.get(f"direct{h}"),
        rules=lab.get(f"bank{h}"),
        clauses=lab.earlier("learn")["clauses"],
    )
    source = call("export", V / "museum", basepin())
    origin = getq(f"graph{h}")["pin"]
    files = [
        "build.py",
        "program.rs",
        "direct.py",
        "train.py",
        "mine.py",
        "link.py",
        "join.cpp",
    ]
    manifest = dict(
        anchor=basepin(),
        h=h,
        proof=digest(getq(f"proof{h}")),
        origin=origin,
        learn=lab.earlier("learn")["pin"],
        structure=digest(c),
        tape=digest(tapes(h)),
        shallow=digest(lab.get(f"shallow{h}")),
        review=digest(lab.get(f"review{h}")),
        code={k: hashfile(lab.here / k) for k in files},
    )
    material = dict(
        tables=fallback(),
        plan=source["plan"],
        models=source["models"],
        manifest=digest(manifest),
        sources=[
            basepin(),
            origin,
            manifest["proof"],
            manifest["learn"],
            manifest["tape"],
            manifest["shallow"],
            manifest["review"],
        ]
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
        else lab.get(f"graph{h}")["pin"]
    )
    e = command("export", db, pin)
    assert e["models"] == source["models"] and e["manifest"] == digest(manifest)
    edges = e["roles"].pop("edges")
    assert e["roles"] == c and all(edges)
    lab.save(
        f"graph{h}", dict(pin=pin, manifest=manifest, edges=edges, counts=e["counts"])
    )
    print(h, e["counts"], flush=True)


if __name__ == "__main__":
    for h in range(6):
        install(h)

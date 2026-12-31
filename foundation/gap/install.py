"""One-way migration and nomination. Input tables and student text are import sources only."""

from trial import *
import hashlib, struct


def hashfile(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def fallback():
    folder = Path("results/championship2")
    with (folder / "compact.bin").open("rb") as f:
        assert f.readline() == b"ZeroRelationsDiagnostic1 mixed 3 256\n"
        data = dict(
            shapes=struct.unpack("<3Q", f.read(24)),
            rows=[],
            filters=[
                list(map(int, x.split()))
                for x in (folder / "filter.rules").read_text().splitlines()
            ],
        )
        for _ in range(256):
            assert f.read(1) == b"\x04"
            data["rows"].append(
                (struct.unpack("<4H", f.read(8)), struct.unpack("<256I", f.read(1024)))
            )
        assert not f.read()
    return data


def select():
    d = {}
    for tag, n in [("dev", 6), ("duo", 3)]:
        rows = [read(Z2 / f"{tag}{h}.gz") for h in range(n)]
        for arm in rows[0]:
            d[arm] = [mean(points(r[arm])) for r in rows]
    win = max((a for a in d if a != "old"), key=lambda a: mean(d[a]))
    return dict(chosen=win, dev=d)


def migrate(h, name):
    p = plan(h, name)
    models = {"old": prior(h)}
    for key in p["members"] + p["pairs"]:
        tag, n = key.split("_")
        models[key] = textof(V / tag, int(n))
    prior_fit = read(R / f"fit{h}.gz")
    sources = [prior_fit["pin"]]
    checks = []
    origin = {
        "base": prior_fit["pin"],
        "championship": hashfile(Path("results/championship2/compact.bin")),
        "rules": hashfile(Path("results/championship2/filter.rules")),
    }
    if name != "old":
        origin["selection"] = digest(select())
        for i in range(6):
            for tag in ["t", "q", "r", "a", "b", "c", "p"]:
                origin[tag + str(i)] = hashfile(V / f"{tag}{i}")
            origin["dev" + str(i)] = hashfile(Z2 / f"dev{i}.gz")
            if i < 3:
                origin["duo" + str(i)] = hashfile(Z2 / f"duo{i}.gz")
        origin["prior"] = [read(R / f"fit{i}.gz")["pin"] for i in range(6)]
        sources += list(k + "-" + v for k, v in origin.items() if isinstance(v, str))
        # Reused during nomination. These are development inputs, never external grants.
        sources += sorted(
            {
                str(group(line[:6]))
                for j in range(6)
                for line in (V / f"t{j}").read_text().splitlines()
            }
        )
        sources += ["dev-" + str(group(s)) for s in read(R / "dev.gz")]
    origin["implementation"] = {
        str(x): hashfile(x)
        for x in [
            E / "src/main.rs",
            E / "src/old.rs",
            E / "runtime.py",
            E / "links.h",
            E / "pair.cpp",
            E / "build.py",
            B / "play.cpp",
            B / "direct.h",
            B / "bits.h",
        ]
    }
    return (
        dict(
            tables=fallback(),
            plan=p,
            models=models,
            manifest=digest(origin),
            sources=sources,
            checks=checks,
        ),
        origin,
    )


def create(h, name, path):
    data, origin = migrate(h, name)
    pin = subprocess.check_output(
        [BIN, "install", path], input=json.dumps(data), text=True
    ).strip()
    print(name, h, pin, path.stat().st_size, flush=True)
    return pin, origin, data


if __name__ == "__main__":
    print(select()["chosen"])
    path = V / "museum"
    pin, _, _ = create(0, "old", path)
    (V / "pin").write_text(pin)

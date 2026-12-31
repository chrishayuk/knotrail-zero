from install import *
from migrate import xrow, reference


def nominate():
    selection = select()
    name = selection["chosen"]
    save(Z2 / "choice.json", selection)
    assert name == "blend"
    for h in range(6):
        path = V / f"player{h}"
        target = Z2 / f"pin{h}.gz"
        if path.exists() and target.exists():
            continue
        pin, manifest, source = create(h, name, path)
        with player(path, pin) as (f, old, cold):
            assert cold["models"] == source["models"] and cold["plan"] == source["plan"]
            assert cold["manifest"] == digest(manifest)
            req = []
            expected = []
            for line in [
                s.split()[0] for s in (V / f"t{h}").read_text().splitlines()[-5:]
            ]:
                for k, spec in cold["models"].items():
                    level = int(spec[0])
                    for j in moves(replay(pack(line))):
                        x = xrow(line, j, level)
                        req.append(dict(name=k, x=x))
                        expected.append(reference(spec, x))
            replayed = call("walk", path, pin, req)
            assert expected == [r["values"] for r in replayed]
            assert games(read(R / "dev.gz"), f) == read(Z2 / f"dev{h}.gz")[name]
            save(
                target,
                dict(
                    pin=pin,
                    manifest=manifest,
                    counts=cold["counts"],
                    bytes=path.stat().st_size,
                    probes=len(req),
                    sums=digest(expected),
                    rules=sum(map(len, cold["models"].values())),
                ),
            )
            print("accepted for test", h, flush=True)


if __name__ == "__main__":
    nominate()

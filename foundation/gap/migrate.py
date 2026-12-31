"""A payload-free cold player and independently traversed graph edits."""

from install import *
import shutil


def xrow(line, col, level):
    buf = (ct.c_ubyte * 256)()
    n = engine.obs(line.encode(), col, level, buf)
    return list(buf[:n])


def reference(spec, x):
    out = []
    for line in spec.splitlines()[1:]:
        data = list(map(int, line.split()))
        assert len(data) == 1 + 4 * data[0]
        i = 0
        while True:
            k, c, r, y = data[1 + 4 * i : 5 + 4 * i]
            if k < 0:
                break
            i = i + 1 if x[k] <= c else r
        out.append(y)
    return out


def split(line, z):
    return [i for i in range(7) if -800000 < z[i] < 800000]


def audit(path, pin):
    data = call("export", path, pin)
    spec = data["models"]["old"]
    assert spec == prior(0)
    rows = read(R / "compare.gz")
    # This process gets only the database, runtime and two binaries.
    with tempfile.TemporaryDirectory(dir=V) as d:
        root = Path(d)
        for z in [V / "policy.lib", BIN]:
            (root / z.parent).mkdir(parents=True, exist_ok=True)
            shutil.copy(z, root / z)
        shutil.copy(E / "runtime.py", root)
        shutil.copy(path, root / "experiment")
        lines = "".join(s + "\n" for s, *_ in rows)
        out = subprocess.check_output(
            [sys.executable, "-I", "runtime.py", "experiment", pin],
            text=True,
            cwd=root,
            input=lines,
        )
        assert list(map(int, out.split())) == [z[3] for z in rows]
        other = subprocess.check_output(
            ["target/release/zero-gap", "base", "experiment", pin],
            cwd=root,
            text=True,
            input=lines,
        )
        assert list(map(int, other.split())) == [z[1] for z in rows]
    print("cold decisions", len(rows), flush=True)
    # Look for a single-tree witness using private openings only.
    model = Forest(spec)
    for root in read(R / "dev.gz"):
        z = model.scores(root)
        inc = base(replay(pack(root)))
        a = choose(z, inc, 5000)
        options = split(root, z)
        if len(options) < 2 or a not in options:
            continue
        features = [xrow(root, j, 3) for j in options]
        scores = [reference(spec, x) for x in features]
        assert all(sum(t) == z[j] for j, t in zip(options, scores))
        for i, values in enumerate(zip(*scores)):
            without = list(z)
            for j, y in zip(options, values):
                without[j] -= y
            a2 = choose(without, inc, 5000)
            if a != a2:
                break
        else:
            continue
        break
    else:
        raise AssertionError("no witness")
    req = [dict(name="old", x=x) for x in features]
    check = call("walk", path, pin, req)
    assert [row["values"] for row in check] == scores
    print("witness", root, i, a, a2, flush=True)
    receipt = dict(
        pin=pin,
        counts=data["counts"],
        bytes=path.stat().st_size,
        decisions=len(rows),
        line=root,
        incumbent=inc,
        columns=options,
        old=a,
        withdrawn=a2,
        tree=i,
        per_tree=check,
    )
    # Private, independent interventions. Each destroys the old execution grant.
    edits = [
        dict(kind="remove", id=data["ids"]["old"][i][0]),
        dict(
            kind="substitute",
            id=data["ids"]["old"][i][0],
            target=data["ids"]["old"][(i + 1) % 220][1],
        ),
        dict(kind="units", id=check[0]["path"][-1], value=40001),
    ]
    for (_edge, first), tree in zip(data["ids"]["old"], spec.splitlines()[1:]):
        _, feature, cut, *_ = map(int, tree.split())
        if feature >= 0 and features[0][feature] > cut:
            break
    edits.append(dict(kind="threshold", id=first, value=30))
    receipt["edits"] = []
    for edit in edits:
        with tempfile.TemporaryDirectory(dir=V) as d:
            db = Path(d) / "case"
            shutil.copy(path, db)
            change = call("mutate", db, pin, edit)
            stale = subprocess.run(
                [BIN, "export", db, pin],
                stdout=subprocess.DEVNULL,
                capture_output=False,
                stderr=subprocess.PIPE,
            )
            assert stale.returncode and b"wrong graph revision" in stale.stderr
            past = call("history", db, pin)
            assert past == data
            with player(db, change["pin"]) as (play_now, _, changed):
                z2 = Forest(changed["models"]["old"]).scores(root)
                assert [r["sum"] for r in call("walk", db, change["pin"], req)] == [
                    z2[k] for k in options
                ]
                assert z2 != z
                action = play_now(root, None)
                if edit["kind"] == "remove":
                    assert action == a2 and tuple(without) == z2
                receipt["edits"].append(
                    dict(edit=edit, choice=action, scores=z2, **change)
                )
    print("restoration passed", flush=True)
    return receipt


if __name__ == "__main__":
    pin = (V / "pin").read_text()
    save(Z2 / "migration.gz", audit(V / "museum", pin))

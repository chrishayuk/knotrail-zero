"""Check dependence on an ending, application and an unrelated sibling across two roots."""

from evaluate import *
import shutil, tempfile


def probe(tag, h, root_ids):
    pin = ar.read(f"graph{h}")["pin"]
    db = folder / f"{h}.db"
    roots = ar.read("roots") if tag == "actions" else getq("roots")
    ps = [roots[i] for i in root_ids]
    with player_for(h) as (f, g), tempfile.TemporaryDirectory(dir=folder) as td:
        samples = [f(p) for p in ps]
        r = samples[0][1][0][1]
        full = command("export", db, pin)
        patterns = full["roles"]["patterns"]
        target = r[0]
        child = patterns[target][-1]
        assert child >= 0 and all(s[1][0][1][0] == target for s in samples)

        def run(prog):
            m = Matcher(prog)
            return [
                decide(m(p)[0], a, z, flags)
                for p, (a, opts, hits, z, flags) in zip(ps, samples)
            ]

        on = run(full["roles"])
        alt = []
        for edge in [
            target,
            child,
            len(patterns) - 1 if target != len(patterns) - 1 else len(patterns) - 2,
        ]:
            dest = Path(td) / str(edge)
            shutil.copyfile(db, dest)
            cut = command(
                "mutate",
                dest,
                pin,
                dict(kind="remove", id=full["roles"]["edges"][edge]),
            )
            e = command("export", dest, cut["pin"])
            p = e["roles"]
            assert command("history", dest, pin) == full
            assert all(e[k] == full[k] for k in ["plan", "models"])
            assert (
                p["patterns"] == patterns and p["clauses"] == full["roles"]["clauses"]
            )
            assert p["edges"] == [
                0 if j == edge else t for j, t in enumerate(full["roles"]["edges"])
            ]
            off = run(p)
            alt.append(dict(edge=edge, edit=cut, off=off))
        assert alt[-1]["off"] == on
        back = run(command("history", dest, pin)["roles"])
        assert on == back
        print(tag, h, root_ids, on, [[z[0] for z in t["off"]] for t in alt], flush=True)
        return dict(
            tag=tag, h=h, ids=root_ids, pin=pin, on=on, experiments=alt, back=back
        )


if __name__ == "__main__":
    ar.record("cuts", json.loads(json.dumps(probe("scope", 1, [2395, 4499]))))


def both(fresh=False):
    h = 1
    with player_for(h) as (f, g), tempfile.TemporaryDirectory(dir=folder) as td:
        dst = Path(td) / "pair"
        shutil.copyfile(folder / "1.db", dst)
        parent = pin = ar.read("graph1")["pin"]
        original = command("export", dst, pin)
        steps = []
        for n in [46, 43]:
            edge = original["roles"]["edges"][n]
            mutation = command("mutate", dst, parent, dict(kind="remove", id=edge))
            parent = mutation["pin"]
            e = command("export", dst, parent)
            assert (
                e["models"] == original["models"]
                and e["roles"]["patterns"] == original["roles"]["patterns"]
            )
            matcher = Matcher(e["roles"])
            choices = []
            for i in [117] if fresh else [2395, 4499]:
                p = ar.read("roots")[i] if fresh else getq("roots")[i]
                a, _, _, z, mask = f(p)
                choices.append(decide(matcher(p)[0], a, z, mask))
            steps.append([n, mutation, choices])
        assert command("history", dst, pin) == original
        print(steps[-1][-1])
        ar.record("joint117" if fresh else "joint", json.loads(json.dumps(steps)))


if __name__ == "__main__":
    both()
    ar.record("quietCut", json.loads(json.dumps(probe("scope", 2, [4640]))))

if __name__ == "__main__":
    both(True)
    ar.record("cut117", json.loads(json.dumps(probe("actions", 1, [117]))))

"""Exploratory high-visit teacher. Reuse the registered scoring rule and native installer."""

from distil import *
from students import model, hashfile, fallback, xrow, reference
import time


def run(h):
    pool = read(H / f"pool{h}.gz")[:512]
    for k in ["high", "narrow"]:
        f = O / f"{k}{h}.gz"
        if f.exists() and model(h, k).exists():
            continue
        stats = Counter()
        tape = []
        t = cpu()
        with pipe([H / ("guide" if k == "high" else "search")]) as ask:
            for row in pool:
                p = row[0]
                if k == "high":
                    z = high(ask, row, stats)
                else:
                    z = list(map(int, ask(f"10 0 {p}")))[:7]
                tape.append(p + " " + " ".join(map(str, z)) + "\n")
        data = "".join(tape).encode()
        lab = cpu() - t
        t = cpu()
        result = subprocess.run(
            [U / "train", "512", "3", "220", "6", str(h + 1), "0"],
            input=data,
            capture_output=True,
            check=True,
        )
        fit = cpu() - t
        spec = result.stdout.decode()
        assert len(spec.splitlines()) == 221
        groups = sorted({str(group(p[:6])) for p, _, _ in pool})
        assert all(int(k) % 2 == 0 for k in groups)
        manifest = dict(
            arm=k,
            seed=1001500 + h,
            labels=hashlib.sha256(data).hexdigest(),
            trees=hashlib.sha256(result.stdout).hexdigest(),
            programme=hashfile(T / "strong.py"),
            target=hashfile(T / "distil.py"),
            teacher=hashfile(T / "guide.rs"),
            generation=(V / "pin").read_text(),
            groups=groups,
        )
        source = dict(
            tables=fallback(),
            plan=plan(0, "old"),
            models={"old": spec},
            manifest=digest(manifest),
            sources=groups
            + [manifest["generation"], digest(manifest), manifest["labels"]],
            checks=[],
        )
        db = model(h, k)
        if db.exists():
            pin = db.with_suffix(".pin").read_text()
        else:
            pin = subprocess.check_output(
                [BIN, "install", db], input=json.dumps(source), text=True
            ).strip()
            db.with_suffix(".pin").write_text(pin)
        with player(db, pin) as (act, base1, exp):
            assert (
                exp["models"] == source["models"]
                and exp["manifest"] == source["manifest"]
                and exp["plan"] == source["plan"]
            )
            xs = [xrow(p, i, 3) for p, _, options in pool[:6] for i in options]
            steps = call("walk", db, pin, [dict(name="old", x=x) for x in xs])
            assert all(
                reference(spec, x) == a["values"]
                for a, x in zip(steps, xs, strict=True)
            )
            dev = games(read(R / "dev.gz"), act, base1)
        write(
            f,
            dict(
                dev=dev,
                pin=pin,
                manifest=manifest,
                stats=dict(stats),
                probes=len(xs),
                counts=exp["counts"],
                bytes=db.stat().st_size,
            ),
        )
        cost = O / f"{k}{h}.json"
        if not cost.exists():
            write(cost, [lab, fit])
        print(k, h, lab, fit, flush=True)


def high(ask, row, stats):
    return scaled(ask, row, stats)


if __name__ == "__main__":
    # Only the two budgets and margin in the frozen label protocol differ.
    import inspect

    script = (
        inspect.getsource(guided)
        .replace("def guided(", "def scaled(")
        .replace("query(256,", "query(4096,")
        .replace("query(512,", "query(4096,")
        .replace("< 48", "< 768")
    )
    assert script.count("query(4096,") == 2 and "< 768" in script
    exec(script)
    for h in range(6):
        for _ in range(300):
            check()
            if (H / f"pool{h}.gz").exists():
                break
            time.sleep(2)
        run(h)

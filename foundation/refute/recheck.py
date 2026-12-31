"""Reconstruct evidence scopes, inspect grants and verify all games with Rust."""

from paths import out, load
from players import replay, write
from certify_path import grant, scope
import subprocess
from pathlib import Path

lab = Path("work/refute")
lab.mkdir(exist_ok=True, parents=True)


def build(name, src, *flags):
    subprocess.run(
        ["rustc", "--edition=2021", "-O", *flags, src, "-o", lab / name], check=True
    )


def validate(name):
    rows = load(out / f"{name}.gz")
    proof = []
    scored = []
    lines = {}
    grants = 0
    challenged = False
    for r in rows:
        p = tuple(bytes.fromhex(r["root"]))
        assert len(p) == 54 and scope(p) == r["binding"]
        for v, m in r["proofs"]:
            proof.append(r["root"] + " " + m + "\n")
            scored.append(v)
        root = None
        for group in r["probes"] + [r["strong"], r["eight"]]:
            for j, (a, b) in enumerate(group):
                for item in (a, b):
                    if item is not None:
                        v, m = item
                        assert lines.setdefault(r["root"] + m, v) == v
                if group is r["eight"]:
                    continue
                assert (b is None) == (a[0] > 0)
                if b and b[0] > 0:
                    assert j == len(group) - 1
                    root = root or replay("o", p)
                    assert grant(root, p, r["binding"], a, b)
                    grants += 1
                    if not challenged:
                        for tag, w in [
                            ("wrong", a),
                            (r["binding"], [1, a[1]]),
                            (r["binding"], [a[0], a[1][:-2]]),
                            (r["binding"], [a[0], "ff" + a[1][2:]]),
                        ]:
                            try:
                                grant(root, p, tag, w, b)
                            except ValueError:
                                continue
                            raise AssertionError("invalid grant")
                        challenged = True
    assert challenged or name == "diagnostic"

    def check(exe, rows, values):
        got = subprocess.check_output([lab / exe], input="".join(rows), text=True)
        assert list(map(int, got.split())) == list(values)

    check("proof", proof, scored)
    check("line", ("o " + m + "\n" for m in lines), lines.values())
    print(name, len(proof), len(lines), grants, flush=True)
    return dict(
        proofs=len(proof),
        distinct_terminal_lines=len(lines),
        replayed_grants=grants,
        negative_tests=4 * int(challenged),
    )


if __name__ == "__main__":
    build("line", "foundation/cup/audit.rs")
    build("proof", "foundation/two/verify.rs", "--cfg", "disc")
    write(
        out / "verified.json",
        {name: validate(name) for name in ("first", "second", "diagnostic")},
    )

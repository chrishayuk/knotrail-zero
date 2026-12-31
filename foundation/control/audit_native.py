"""End-to-end game verification and negative overlap controls for the native extension."""

from teach import out, g, programs
from verify_control import audit, live, replay, key
from native_exam import policies
from authority import decide
import tempfile
import subprocess
import sys
from pathlib import Path


def run(online):
    rows = [g.load(out / f"panel{k}.gz") for k in [11, 12]]
    assert [[root for root, p in z] for z in rows] == g.load(out / "native-starts.json")
    roots = sum(
        [
            *g.load(out / "starts.json"),
            *g.load(out / "extra.json"),
            *g.load(out / "native-starts.json"),
        ],
        [],
    )
    assert (
        len(roots)
        == 1120
        == len({key("o", replay("o", bytes.fromhex(root))) for root in roots})
    )
    n, paths = audit(rows[0] + rows[1])
    with tempfile.TemporaryDirectory() as d:
        exe = Path(d) / "audit"
        subprocess.run(
            ["rustc", "--edition=2021", "-O", "foundation/cup/audit.rs", "-o", exe],
            check=True,
        )
        assert list(paths.values()) == list(
            map(
                int,
                subprocess.check_output(
                    [exe], input="".join("o " + s + "\n" for s in paths), text=True
                ).split(),
            )
        )
    print(len(paths), "distinct", n, "referenced", flush=True)
    g.write(
        out / "native-audit.json",
        dict(roots=len(roots), references=n, paths=len(paths)),
    )
    if not online:
        return
    old = programs()
    models = policies()
    count = 0
    for j, p in enumerate(rows):
        for i, entries in enumerate(old):
            suffix, gates = models[(i + j) % 6]
            for name, gate in gates.items():
                root, pairs = p[i]
                table = [dict(decision=gate)] + suffix
                for seat, s in enumerate(pairs[i]):
                    t = decide(s, table)
                    assert live(root, seat, entries, table, 25) == (*s[t][:2], t)
                    count += 1
    g.write(out / "native-live.json", dict(games=count))
    print("live", count)


if __name__ == "__main__":
    run("--offline" not in sys.argv)

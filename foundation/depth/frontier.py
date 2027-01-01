"""Post-freeze descriptive audit. Only this examiner can see per-action perfect outcomes."""

from lab import *
from report import blocks
from review import data

assert disc
scanner = Path("foundation/novel/independent.rs").read_text().split("fn main()")[0]
code = (
    scanner
    + """
fn main(){
    for line in io::stdin().lines(){
        let s=bytes(&line.unwrap()).fold(((1 << 28) | (1 << 35), (1 << 27) | (1 << 36)), play);
        let v=legal(s).into_iter().filter(|a|ceiling(play(s,*a),false,0,&HashMap::new())).collect::<Vec<_>>();
        println!("{:?}",v);
    }
}
"""
)
(work / "frontier.rs").write_text(code)
subprocess.run(
    [
        "rustc",
        "-Adead_code",
        "--edition=2021",
        "-O",
        work / "frontier.rs",
        "-o",
        work / "frontier",
    ],
    check=True,
)
import json


def inspect(rows, aliases=None):
    first = subprocess.check_output(
        [work / "frontier"], input="".join(r["root"] + "\n" for r in rows), text=True
    )
    results = []
    for i, (r, line) in enumerate(zip(rows, first.splitlines(), strict=True)):
        s = replay(r["root"])
        assert empty(s) == 8
        wins = json.loads(line)
        old = [base(s, k) for k in (1, 0, 2)]
        cases = []
        for h in range(6):

            def arm(n):
                t, w = (
                    r["data"][aliases[h][n]]
                    if aliases
                    else r["data"][h]["6" if n == "6" else "inherit"]
                )
                m = int(t[:2], 16)
                assert not w or m in wins
                return [m, w]

            a, b = arm("6"), arm("8")
            assert a[0] == old[0]
            cases.append([a, b])
        results.append(
            dict(id=i, root=r["root"], winning=wins, proposals=old, changes=cases)
        )
    special = [
        r
        for r in results
        if not set(r["winning"]).intersection(r["proposals"])
        and any(b[1] for a, b in r["changes"])
    ]
    print(
        len(rows),
        sum(bool(r["winning"]) for r in results),
        len(special),
        [
            (r["id"], r["winning"], r["proposals"], sum(b[1] for a, b in r["changes"]))
            for r in special
        ],
    )
    return results


save(
    out / "winning.gz",
    dict(
        initial=inspect(
            [r for b in blocks("o", "eight") for r in b], read(out / "o-eight.json")
        ),
        transfer=inspect(data("eight")),
    ),
)

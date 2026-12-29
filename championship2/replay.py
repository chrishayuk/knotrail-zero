"""Check the deployed Direct against every DISCOVER holdout choice."""
from pathlib import Path
from subprocess import check_output
from hashlib import sha256

root = Path("results/championship2")
evidence = Path("results/discover")
manifest = {Path(p).name: h for h,p in (line.split() for line in
                                        (evidence/"players.sha256").read_text().splitlines())}
for current, original in [("compact.bin", "compact-mixed.diag.initial"),
                          ("filter.rules", "307120-1024-fit.rules")]:
    assert sha256((root/current).read_bytes()).hexdigest() == manifest[original]

lines = [r.split()[1] for r in Path("work/discover/308005.train").read_text().splitlines()]
for role, name in [("direct","full"),("filter","filter")]:
    expected, = [row.split()[2] for row in (evidence/"choices.txt").read_text().splitlines()
                 if row.startswith(f"holdout {name} ")]
    moves = check_output(["championship2/target/release/zero-iii", role],
                         input="".join(s+"\n" for s in lines), text=True)
    assert "".join(row.split()[0] for row in moves.splitlines()) == expected
    print(role,len(expected),"identical decisions")

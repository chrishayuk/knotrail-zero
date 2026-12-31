"""Replay the delivered states via the independent ray scanner, including both starting turns."""

from analyse import *
import subprocess

scratch = Path("work/progressive")
src = (
    Path("foundation/novel/independent.rs").read_text().split("fn main()")[0]
    + """
fn main(){
  for line in io::stdin().lines() {
    let line=line.unwrap(); let mut f=line.split(',');
    let s=bytes(f.next().unwrap()).fold(((1<<28)|(1<<35),(1<<27)|(1<<36)),play);
    assert!((s.0|s.1).count_ones()==58 || legal(s).is_empty());
    let own=f.next()==Some("1");
    let mut p=bytes(f.next().unwrap());
    assert_eq!(proof(s,own,&mut p),f.next()==Some("1"));
    assert!(p.next().is_none() && f.next().is_none());
  }
}
"""
)
scratch.mkdir(parents=True, exist_ok=True)
(scratch / "finish.rs").write_text(src)
subprocess.run(
    [
        "rustc",
        "--edition=2021",
        "-O",
        "-Adead_code",
        scratch / "finish.rs",
        "-o",
        scratch / "proofs",
    ],
    check=True,
)
for k in ["one", "two"]:
    aliases = get(k + ".json")
    evidence = get(k + "-proof.gz")
    checks = []
    wins = {a: 0 for a in ["rc", "learned", "512"]}
    for h, aa in enumerate(aliases):
        receipts = iter(evidence[h])
        for row in rows(k):
            for a in wins:
                for seat, s in enumerate(row["seats"]):
                    p, own, t, y = next(receipts)
                    assert (row["root"] + s["games"][aa[a]][0]).startswith(
                        p
                    ) and own == int(len(p) // 2 % 2 == seat)
                    wins[a] += y
                    checks.append(f"{p},{own},{t},{y}")
        assert next(receipts, None) is None
    assert wins == get(k + "-finish.json")["wins"]
    subprocess.run(
        [scratch / "proofs"], input="\n".join(checks) + "\n", text=True, check=True
    )
    print(k, len(checks), wins)

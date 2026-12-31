from lab import *

roots = [p for ps in read(out / "c0-roots.gz") for p in ps[::3]]
for k, cmd, pre in [
    (1, ["championship2/target/release/cup-c4"], "0 0 0 1 "),
    (
        0,
        [
            "target/release/examples/challenge",
            "results/championship/direct.model",
            "0",
            "0",
        ],
        "1 ",
    ),
]:
    replies = subprocess.check_output(
        cmd,
        input="".join(pre + "".join(map(str, bytes.fromhex(p))) + "\n" for p in roots),
        text=True,
    ).splitlines()
    assert [int(t.split()[0]) for t in replies] == [base(replay(p), k) for p in roots]
    print(k, len(roots))

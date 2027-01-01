"""Replay both seats at actual simulation counts. Check eligibility, credits and seeds."""

from guided import *

build()
proc = subprocess.Popen([exe], text=True, stdin=-1, stdout=-1)
rows = read(Z / "bank.gz") + read(Z / "repeat.gz")
rc = frozen(0)
summary = []
for lo, hi in [(0, 256), (256, 768)]:
    n = 0
    investigated = 0
    divergent = 0
    spent = 0
    earned = 0
    biggest = 0.0
    dispatch = 0
    wdl = [0] * 3
    for i in range(lo, hi, 16):
        guard()
        for j, v in enumerate(read(Z / f"bank-{i}.gz"), i):
            root = rows[j]
            for seat, (seq, y, record) in enumerate(v["5"]):
                wdl[1 - y] += 1
                credit = [0.0, 0.0]
                s = replay(root)
                for k, (m, row) in enumerate(
                    zip(bytes.fromhex(seq), record, strict=True)
                ):
                    assert m in moves(s)
                    if m != 64:
                        side = k % 2
                        own = side == seat
                        sims, calls, t, mode, us = row
                        assert mode == (5 if own else 0)
                        credit[side] = 800 + (
                            credit[side] if own else min(credit[side], 0)
                        )
                        assert us == max(1, int(min(5000, credit[side])))
                        credit[side] -= t
                        a, b, c, _ = query(
                            proc, *s, mode, 974900 + j, len(root) // 2 + k, us, sims
                        )
                        assert [int(a), int(b), int(c)] == [m, sims, calls]
                        if own:
                            trigger = empty(s) <= 16 and pick(s, rc) != base(s)
                            assert trigger == (sims > 0)
                            investigated += trigger
                            divergent += int(m != pick(s, rc))
                            dispatch += 1
                            spent += t
                            earned += 800
                            biggest = max(biggest, -credit[side])
                        n += 1
                    s = play(s, m)
                assert (
                    not moves(s) and sign(margin(s)) * (-1) ** (len(record) + seat) == y
                )
    summary.append(
        dict(
            wdl=wdl,
            decisions=n,
            player=dispatch,
            investigated=investigated,
            overrides=divergent,
            us=spent,
            credit=earned,
            peakOverrun=biggest,
        )
    )
    print(summary[-1], flush=True)
proc.stdin.close()
assert proc.wait() == 0
save(Z / "verified-clock.json", summary)

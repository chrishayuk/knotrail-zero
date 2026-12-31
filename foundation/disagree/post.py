"""Audit all arms on previously exposed decisions after the nomination has closed."""

from common4 import *

if __name__ == "__main__":
    z = read(O / "teacher.gz")
    lines = [
        p + s[:i]
        for p, pair in zip(z["roots"], z["games"]["direct"])
        for seat, (s, _) in enumerate(pair)
        for i in range(seat, len(s), 2)
    ]
    for h in range(6):
        check()
        bank = {}
        for k in arms + ["prefix"]:
            with openfit(h, k) as (act, _, _):
                bank[k] = "".join(str(act(p, None)) for p in lines)
        write(L / f"diagnostic{h}.gz", bank)
        print(h, len(lines), flush=True)

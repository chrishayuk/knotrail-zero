from common import out, load, write
from fit import acquire

seal = load(out / "seal.json")
assert len(seal) == 36
write(
    out / "all-sealed.json",
    dict(seal, **{f"{h}-reverse": acquire(h, "reverse") for h in range(6)}),
)

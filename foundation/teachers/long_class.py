"""Historical assessment only for the secondary higher-budget Guided run."""

from shared import *

lab = Path(os.getenv("RC2_ARENA", "../foundation-learn/work/long"))
cases = read(R / "labels.gz")
out = []
with pipe([lab / "cup-c4"]) as ask:
    for j in range(0, len(cases), 256):
        check()
        file = H / f"long-class{j}.gz"
        if not file.exists():
            write(
                file,
                [
                    int(ask("1 4096 0 0 " + unpack(p))[0])
                    for p, *_ in cases[j : j + 256]
                ],
            )
        out += read(file)
write(O / "long-class.gz", out)

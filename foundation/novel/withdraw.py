"""Secondary intervention before examination. Disable the four-empty layer."""

from acquire import assess, read, save, out, replay


def force():
    records = []
    for h, d in enumerate(read(out / "frozen.gz")):
        roots = read(out / f"roots{h}.gz")[1][960:]
        tapes = read(out / f"tapes{h}-1.gz")["withParent"][960:]
        score, switched = assess(
            [replay(bytes.fromhex(p)) for p in roots], tapes, d["main"][1]
        )
        records.append(dict(fit=h, score=score, switched=switched, reenable=score > 0))
    save(out / "withdraw.json", records)
    print(records)


if __name__ == "__main__":
    force()

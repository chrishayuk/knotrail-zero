"""Post-freeze assessment only. Reads every newly trained student from its own repository."""

from students import *


def assessment():
    labels = read(R / "labels.gz")
    cases = [unpack(p) for p, *_ in labels]
    for h in range(6):
        for _ in range(300):
            if (O / "selection.json").exists() and (O / f"narrow{h}.gz").exists():
                break
            check()
            time.sleep(2)
        assert (O / "selection.json").exists()
        scores = {}
        for k in arms + ["narrow", "high"]:
            item = read(O / f"graphs{h}.gz")[k] if k in arms else read(O / f"{k}{h}.gz")
            with player(model(h, k), item["pin"]) as (act, _, exp):
                assert digest(item["manifest"]) == exp["manifest"]
                scores[k] = [act(p, None) for p in cases]
        write(O / f"actions{h}.gz", scores)
        print("graded", h, flush=True)


if __name__ == "__main__":
    assessment()

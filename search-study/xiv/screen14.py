import json
from common14 import (
    training,
    held,
    Sampler,
    work,
    out,
    policy,
    prior,
    signature,
    run,
    cpu,
    receipt,
    put,
    pairs,
)


def main():
    t = cpu()
    rows, _ = Sampler(prior()).sample("roots", "1-restore-0", 16384, 180000000)
    screen = work / "screen"
    screen.write_text(pairs(rows))
    put(out / "screen.gz", rows)
    counts = {}
    fixtures = {}
    used = set()
    for label, seeds, limit in [
        ("train", training, 6),
        ("add", held, 3),
        ("restore", held, 6),
    ]:
        if label == "add":
            used.update(signature(r) for s in training for r in policy(s, "restore"))
            used.add(signature(policy(101, "restore")[176]))
        for s in seeds:
            terms = policy(s, label)
            forbidden = used.copy()
            if label == "add":
                forbidden.update(map(signature, policy(s, "restore")))
            freq = json.loads(run("screen", s, label, screen))
            assert len(freq) == len(terms)
            counts[f"{s}-{label}"] = freq
            selected = []
            for i in sorted(range(len(freq)), key=lambda i: -freq[i]):
                if len(selected) == limit or freq[i] < 48:
                    break
                sig = signature(terms[i])
                if sig in used or sig in forbidden:
                    continue
                key = f"{s}-{label}-{i}"
                fixtures[key] = dict(term=terms[i], changes=freq[i])
                used.add(sig)
                selected.append((i, freq[i]))
            print(s, label, selected, flush=True)
    put(out / "screen.json", dict(counts=counts, fixtures=fixtures))
    receipt("screen", t)


if __name__ == "__main__":
    main()

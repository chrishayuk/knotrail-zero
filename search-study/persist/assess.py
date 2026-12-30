"""External assessment only. Tests all legal futures under arbitrary play."""

import csv
import json
import gzip
import random
import sys
from collections import Counter
from util import iv, out, programs, save, table
from games import evaluate, game, load, replay
from transfer import bit, members, coords
from mine import direction, categories, codebook, layers


def infer(b, known, model, use_links=True):
    keys = {(y, x): row for y, x, *row in model}
    empty = set(range(64)) - b.keys()
    sources = {
        a: [keys[d] for d in {direction(a, p) for p in empty} if d in keys] for a in b
    }
    seq = [known]
    while True:
        delta = 0
        for a in b:
            if known >> a & 1:
                continue
            state = categories(b, a, known if use_links else 0)
            if not any(
                all(v >> t & 1 for v, t in zip(rule, state)) for rule in sources[a]
            ):
                delta |= 1 << a
        if not delta:
            return seq
        known |= delta
        seq.append(known)
        assert len(seq) <= 65


def snapshots():
    for r in csv.DictReader((iv / "results/trees.csv").open()):
        yield (
            [
                int(p, 16) if p != "--" else -1
                for p in [r["path"][i : i + 2] for i in range(0, len(r["path"]), 2)]
            ],
            r,
        )


def batch(name):
    if name == "old":
        pairs = list(snapshots())
    elif name == "dev":
        pairs = [(p, None) for p in load(8)["random"]]
    else:
        path = out / "fresh.gz"
        if not path.exists():
            assert "run" in sys.argv
            from reversi_audit import sym

            rng = random.Random(674504)
            known = set()
            paths = []
            for p in [p for p, _ in snapshots()] + load(8)["random"]:
                b, s = replay(8, p)
                known.add(sym(*(bit(i for i in b if b[i] == c) for c in (s, -s))))
            while len(paths) < 512:
                p = game(8, rng, False)
                if not p:
                    continue
                b, s = replay(8, p)
                key = sym(*(bit(i for i in b if b[i] == c) for c in (s, -s)))
                if key in known:
                    continue
                known.add(key)
                paths.append(p)
            save(path.name, gzip.compress(json.dumps(paths).encode(), mtime=0))
        pairs = [(p, None) for p in json.loads(gzip.decompress(path.read_bytes()))]
    for path, record in pairs:
        b, stats, bad = evaluate(8, path)
        if record:
            assert bit(bad) == int(record["changes"]) & bit(b)
            assert stats == [int(record[k]) for k in ("nodes", "passes", "leaves")]
        yield b, stats, bit(bad), bad, path


def levels():
    return [json.loads((out / f"learner-{i}.json").read_text()) for i in range(3)]


def assess():
    measures = "marked refuted failed_positions new_correct lost repeated depth"
    models = levels()
    books = [codebook(p) for p in programs]
    rows = []
    examples = {}
    categories_out = []
    experiments = []
    for name in ["old", "dev", "fresh"]:
        counts_by_arm = {}
        totals = Counter()
        bins = Counter()
        for j, (b, counts, changed, witness, path) in enumerate(batch(name)):
            stable = bit(b) & ~changed
            totals.update(
                dict(
                    roots=1,
                    permanent=stable.bit_count(),
                    nodes=counts[0],
                    passes=counts[1],
                    paths=counts[2],
                )
            )
            for i, book in enumerate(books):
                init = layers(b, book)
                old = init["links"]
                assert not old & changed

                def score(arm, mode, mask, rounds):
                    key = (i, arm, mode)
                    current = counts_by_arm.setdefault(key, Counter())
                    current.update(
                        dict(
                            marked=mask.bit_count(),
                            refuted=(mask & changed).bit_count(),
                            failed_positions=bool(mask & changed),
                            new_correct=(mask & stable & ~old).bit_count(),
                            lost=(old & ~mask).bit_count(),
                            repeated=int(rounds > 1),
                        )
                    )
                    current["depth"] = max(current["depth"], rounds)
                    if mask & changed and str(key) not in examples:
                        a = next(members(mask & changed))
                        examples[str(key)] = dict(
                            panel=name, index=j, target=a, moves=witness[a]
                        )

                score("links", "prior", old, 0)
                for arm, known in init.items():
                    series = infer(b, known, models[i]["2048"][arm], arm != "plain")
                    score(
                        arm,
                        "once",
                        series[min(1, len(series) - 1)],
                        min(1, len(series) - 1),
                    )
                    score(arm, "repeat", series[-1], len(series) - 1)
                    if i == 2 and arm == "links" and name == "old":
                        for a in members(stable & ~old):
                            y, x = divmod(a, 8)
                            dist = min(y, x, 7 - x, 7 - y)
                            index = next(
                                (k for k, v in enumerate(series) if v >> a & 1), 0
                            )
                            bins[
                                dist,
                                "later"
                                if index > 1
                                else "first"
                                if index
                                else "unresolved",
                            ] += 1
                        if len(series) > 3 and "chain" not in examples:
                            examples["chain"] = dict(
                                index=j,
                                path=path,
                                additions=[
                                    coords(v & ~(series[k - 1] if k else 0), 8)
                                    for k, v in enumerate(series)
                                ],
                            )
        print(name, totals, flush=True)
        experiments.append(
            [name, *[totals[k] for k in "roots permanent nodes passes paths".split()]]
        )
        for (i, arm, mode), s in counts_by_arm.items():
            rows.append([name, i, arm, mode, *[s[k] for k in measures.split()]])
        if name == "old":
            for d in range(4):
                categories_out.append(
                    [d, *[bins[d, k] for k in ["first", "later", "unresolved"]]]
                )
    table("diagnostic.csv", "panel model input schedule " + measures, rows)
    table("missing.csv", "inset first later unresolved", categories_out)
    table("audit.csv", "panel roots permanent nodes passes paths", experiments)
    save("witnesses.json", json.dumps(examples, indent=1) + "\n")


if __name__ == "__main__":
    sys.path.insert(0, "search-study/iii")
    assess()

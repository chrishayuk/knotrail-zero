"""Fresh qualification. This process has no way to fit or admit a computation."""

from game import *
from roots import excluded, repair
from model import decision, layer
from time import process_time
from collections import defaultdict
import sys


def collection():
    data = read(out / "frozen.gz")
    assert (
        digest(data)
        == "0db52afb7e69cb13d58e3779ec5721cf4f44bc4632c9c824fb42e299c1bdff8e"
    )
    check = read(out / "withdraw.json")
    return index(data, check)


def index(data, check=None):
    aliases = []
    unique = {}
    stages = [None]
    keys = {digest(None): 0}
    for h, fit in enumerate(data):
        a = {}
        if check:
            fit["recheck"] = fit["main"] if check[h]["reenable"] else fit["noMiddle"]
        for name, chain in fit.items():
            rule = []
            for spec in chain:
                k = digest(spec)
                if k not in keys:
                    keys[k] = len(stages)
                    stages.append(spec)
                rule.append(keys[k])
            code = tuple(rule)
            a[name] = unique.setdefault(code, len(unique))
        aliases.append(a)
    return aliases, list(unique), stages


def roots():
    seen = excluded()
    for h in range(6):
        for group in read(out / f"roots{h}.gz"):
            for p in group:
                k = sym(replay(bytes.fromhex(p)))
                assert k not in seen
                seen.add(k)
    panels = []
    for j in range(2):
        rng = Random(928210 + j)
        panels.append(
            dict(
                ends=[sample(rng, 54, seen) for i in range(256)],
                starts=[sample(rng, 8 + 8 * (i % 2), seen) for i in range(128)],
            )
        )
    return panels


def probe(s, tape):
    ys = []
    for role in range(6):
        seed = tape.getrandbits(64)
        for k in [1, 0]:
            side = 1
            b = s
            rng = Random(seed)
            while ms := moves(b):
                m = (
                    direct(b, k)
                    if side == 1
                    else (direct(b, 1 - role) if role < 2 else rng.choice(ms))
                )
                b = play(b, m)
                side = -side
            ys.append(side * sign(diff(b)))
    return ys


def simulate(p, bank, stages, game=False, seat=0, archived=None, opponent=None):
    root = replay(bytes.fromhex(p))
    probes = {}
    mapset = {}

    @lru_cache(None)
    def action(s, k):
        if not k:
            return direct(s)
        if isinstance(stages[k], str):

            def rank(m):
                after = play(s, m)
                score = (
                    -diff(after)
                    if stages[k] == "discs"
                    else -lib.legal_mask(*after).bit_count()
                )
                return score, m == direct(s), -m

            return max(moves(s), key=rank)
        return decision(s, [stages[k]] * 3)

    def pick(s, mode, suffix, prior):
        if len(moves(s)) == 1 and moves(s) == (64,):
            return 64, prior
        j = layer(s)
        if j >= 3:
            return direct(s), prior
        if type(mode) == int:
            return action(s, bank[mode][j]), prior
        if mode in ["A", "B", "C"]:
            return direct(s, {"A": 1, "B": 0, "C": 2}[mode]), prior
        if prior == -1 or mode != "hold":
            prev = 0 if prior == -1 or mode == "reset" else prior
            key = suffix.hex()
            if key not in probes:
                if archived is not None:
                    probes[key] = archived[key]
                else:
                    probes[key] = probe(s, Random(int(digest(["novel", p, key]), 16)))
            y = probes[key]
            switch = any(a <= 0 < b for a, b in zip(y[prev::2], y[1 - prev :: 2]))
            prior = prev ^ int(switch)
        return direct(s, 1 - prior), prior

    def trace(mode):
        seq = []

        def visit(s, us, prior, suffix):
            ms = moves(s)
            if not ms:
                return diff(s) * (1 if us else -1) > 0
            if not us:
                return all(
                    visit(play(s, m), True, prior, suffix + bytes([m])) for m in ms
                )
            m, new = pick(s, mode, suffix, prior)
            seq.append(m)
            return visit(play(s, m), False, new, suffix + bytes([m]))

        ok = visit(root, True, -1, b"")
        return [bytes(seq).hex(), int(ok)]

    def match(mode):
        s = root
        seq = b""
        prior = -1
        while moves(s):
            if len(seq) % 2 == seat:
                m, prior = pick(s, mode, seq, prior)
            else:
                m = direct(s) if opponent is None else opponent(s, len(seq))
            seq += bytes([m])
            s = play(s, m)
        return [seq.hex(), sign(diff(s)) * (-1) ** (len(seq) - seat)]

    evaluate = match if game else trace
    result = dict(
        path=p,
        refs={
            name: evaluate(name) for name in ("A", "B", "C", "hold", "reset", "retain")
        },
        players=[evaluate(k) for k in range(len(bank))],
        probes=probes,
    )
    if game:
        return result

    # Unrestricted minimax or OR over the offered actions on our turn only.
    @lru_cache(None)
    def possible(s, us, k):
        ms = moves(s)
        if not ms:
            return diff(s) * (1 if us else -1) > 0
        if not us:
            return all(possible(play(s, m), True, k) for m in ms)
        if k:
            key = "%016x%016x" % s
            if key not in mapset:
                mapset[key] = [direct(s, j) for j in [1, 0, 2]]
            ms = mapset[key][:k]
        return any(possible(play(s, m), False, k) for m in ms)

    result["ceil"] = [int(possible(root, True, k)) for k in (0, 2, 3)]
    result["offers"] = mapset
    return result


def main():
    start = process_time()
    aliases, bank, stages = collection()
    save(out / "index.json", dict(aliases=aliases, bank=bank))
    panels = roots()
    save(out / "exam.json", panels)
    print("programme count", len(bank), "unique levels", len(stages), flush=True)
    for j in range(2):
        for kind in ("ends", "starts"):
            for k in range(len(panels[j][kind]) // 32):
                file = out / f"{kind}{j}-{k}.gz"
                paths = panels[j][kind][32 * k : 32 * k + 32]
                if file.exists() and "--check" not in sys.argv:
                    old = read(file)
                    assert [
                        r["path"] if kind == "ends" else r[0]["path"] for r in old
                    ] == paths
                    continue
                rows = [
                    (
                        simulate(p, bank, stages)
                        if kind == "ends"
                        else [simulate(p, bank, stages, True, seat) for seat in [0, 1]]
                    )
                    for p in paths
                ]
                save(file, rows)
                print(file.name, round(process_time() - start, 1), flush=True)
    # Preserve the old exposures. No regeneration of their random tapes.
    for j in range(3):
        prior = read(repair / f"panel{j}.gz")
        w = read(repair / f"witness{j}.gz")
        slim = list(dict.fromkeys(a["main"] for a in aliases))
        for k in range(8):
            file = out / f"old{j}-{k}.gz"
            data = []
            for i in range(64 * k, 64 * (k + 1)):
                r = simulate(
                    bytes(prior["paths"][i]).hex(),
                    [bank[l] for l in slim],
                    stages,
                    archived=w[i]["tapes"],
                )
                for name in ("reset", "hold", "retain"):
                    flag, stream, _ = w[i]["trials"][name]
                    assert r["refs"][name] == [stream, flag]
                for name in ("A", "B"):
                    flag, stream, *_ = prior["proofs"][prior["models"][name]["key"]][i]
                    assert r["refs"][name] == [stream, flag]
                r["older"] = int(any(i in v["wins"] for v in prior["models"].values()))
                del r["probes"]
                data.append(r)
            save(file, data)
        print("archive", j, round(process_time() - start, 1), flush=True)


if __name__ == "__main__":
    main()

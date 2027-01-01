"""A two-byte priority, before and after it becomes a deployed feature."""

from pathlib import Path
import tempfile
from data import put, read, out, w, freeze
from follow import dst, path, payload
from run import prepare, tool, parse
from examine import play
from confirm import matches
from outcomes import payoff, compare
import gzip
import shutil
import sys

folder = out / "single"
folder.mkdir(exist_ok=True)


def mute(terms):
    return [t if t[1:3] != [3, 16] else t[:5] + [0] for t in terms]


def probe(k, restore=False):
    with tempfile.TemporaryDirectory(dir=w) as d:
        root = Path(d)
        f = root / "state"
        locked = read(path(k, "K1"))
        a = read(path(k, "A"))
        if not restore:
            raw, meta = payload(k, "K1")
            assert meta["directory"] == 2 and meta["weights"] == 0
            first, _ = prepare(root, raw, "P")
            assert first == locked[0]
            assert first["digest"] == a[0]["digest"] and first["pool"] == 1
            if not k and not (folder / "entry.gz").exists():
                freeze(folder / "entry.gz", gzip.compress(f.read_bytes(), mtime=0))
        else:
            shutil.copy2(w / "learn", root / "learn")
            f.write_bytes(gzip.decompress((folder / "entry.gz").read_bytes()))
        original = f.read_bytes()
        answers = {}
        for action, goal in [("vi-cut", a), ("vi-retain", locked)]:
            f.write_bytes(original)
            text, _ = tool(root, action, "state")
            part = text.split("rewire ")[-1]
            initial = parse(part[part.index("snapshot ") :])[0]
            assert initial["digest"] == locked[0]["digest"]
            t, _ = tool(root, "vi-step", "state", 2)
            track = parse(t)
            for check, reference in zip(track, goal[1:3], strict=True):
                for key in ("offer", "terms", "selected", "digest", "loss", "share"):
                    assert check[key] == reference[key]
            answers[action] = [r["pin"] for r in [initial, *track]]
        f.write_bytes(original)
        for j in (1, 2):
            z, _ = tool(root, "vi-step", "state", 1)
            before = parse(z)[0]
            assert before == locked[j]
            saved = f.read_bytes()
            off = mute(before["terms"])
            item = dict(
                learned=sum(t[1:3] == [3, 16] for t in before["terms"]),
                live=before["pin"],
            )
            if off != before["terms"]:
                text = tool(root, "vi-mute", "state", 3, 16)[0]
                altered, back = parse(text)
                assert altered["terms"] == off and back["terms"] == before["terms"]
                assert back["digest"] == before["digest"]
                item.update(
                    silent=altered["pin"],
                    restored=back["pin"],
                    off=altered["digest"],
                    before=before["digest"],
                )
            f.write_bytes(saved)
            answers[str(j)] = item
        return answers


def tournament(k):
    target = folder / f"games-{k}.gz"
    cost = w / f"pair-{k}.cost"
    if cost.exists() and target.exists():
        return
    t = read(path(k, "K1"))[2]["terms"]
    panel = {"K1.2": t, "muted": mute(t)}
    spent = play(
        k, panel, folder, read(dst / f"o-{k}.gz"), list(panel), 62010001 + 256 * k
    )
    earlier = read(dst / f"games-{k}.gz")
    j = earlier["names"].index("K1.2")
    assert [r[j] for r in earlier["rows"]] == [r[0] for r in read(target)["rows"]]
    put(cost, spent)
    print("replayed", k, spent, flush=True)


def metrics():
    z = read(folder / "margins.json.gz")
    o = read(dst / "margins.json.gz")
    main = [payoff(z[str(k)]["K1.2"]) for k in range(36)]
    silent = [payoff(z[str(k)]["muted"]) for k in range(36)]
    control = [payoff(o[str(k)]["A.2"]) for k in range(36)]
    ans = {
        "intact-minus-silent": compare(main, silent),
        "silent-minus-A": compare(silent, control),
    }
    put(folder / "contrasts.json", ans)
    print({a: v["learner_panel"] for a, v in ans.items()})


if __name__ == "__main__":
    if "probe" in sys.argv:
        put(folder / "edits.json.gz", [probe(k) for k in range(36)])
    if "check" in sys.argv:
        assert probe(0, True) == read(folder / "edits.json.gz")[0]
    if "games" in sys.argv:
        for k in range(36):
            tournament(k)
        if not (folder / "assessment-costs.json").exists():
            put(
                folder / "assessment-costs.json",
                [read(w / f"pair-{k}.cost") for k in range(36)],
            )
        matches(folder, 36, dst)
        metrics()

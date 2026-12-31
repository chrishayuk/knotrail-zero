"""Training-side argument mining. No match or solver labels."""

from common4 import *
from collections import defaultdict

fragment = Path("target/release/fragment")


def command(op, db, pin="", inputs=None):
    return json.loads(
        subprocess.check_output(
            [fragment, op, db, pin], input=json.dumps(inputs), text=True
        )
    )


def canonical(a, b, c):
    return min((b - a, c - a), (a - b, a - c))


def winning(s):
    return [i for i in moves(s) if margin(play(s, i)) < 0 and not moves(play(s, i))]


def attack(s):
    # A legal win in a single landing for the other side.
    return winning((s[1], s[0]))


def patterns(p, a):
    s = play(replay(pack(p)), a)
    if not moves(s) or winning(s):
        return
    forced = attack(s)
    if len(forced) != 1:
        return
    b = forced[0]
    reply = play(s, b)
    for c in moves(reply):
        end = play(reply, c)
        if moves(end) and not winning(end) and len(attack(end)) >= 2:
            yield b, c


def extract(h):
    one, two, _ = read(L / f"tape{h}.gz")
    use = defaultdict(set)
    lessons = []
    for p, z, *_ in one + two:
        for a, y in enumerate(z):
            if y < 900:
                continue
            for b, c in patterns(p, a):
                use[canonical(a, b, c)].add(group(p[:6]))
                lessons.append([p, a, b, c])
    bindings = [list(k) for k in sorted(use) if len(use[k]) >= 2]
    assert bindings
    anchor = (V / "pin").read_text()
    exp = call("export", V / "museum", anchor)
    manifest = dict(
        anchor=anchor,
        origins=read(L / f"uniform{h}.gz")["pin"],
        trace=digest(lessons),
        code=[
            hashfile(A / f)
            for f in ("mine.py", "lemma.rs", "build_lemma.py", "static.cpp")
        ],
    )
    data = dict(
        tables=fallback(),
        plan=exp["plan"],
        models=exp["models"],
        manifest=digest(manifest),
        sources=[anchor, manifest["origins"], digest(lessons)]
        + sorted(set(str(group(p[:6])) for p, *_ in one + two)),
        checks=[],
        bindings=bindings,
    )
    db = path(h, "fragment")
    dest = L / f"fragment{h}.gz"
    if not db.exists():
        pin = subprocess.check_output(
            [fragment, "install", db], input=json.dumps(data), text=True
        ).strip()
    else:
        pin = read(dest)["pin"]
    reopen = command("export", db, pin)
    calls = reopen["fragment"]
    assert reopen["manifest"] == digest(manifest) and exp["models"] == reopen["models"]
    assert [r["offset"] for r in calls] == bindings and len(
        {c["invoke"] for c in calls}
    ) == 1
    print(h, len(lessons), len(use), len(bindings), flush=True)
    write(dest, dict(pin=pin, manifest=manifest, calls=calls, lessons=lessons))


if __name__ == "__main__":
    for h in range(6):
        extract(h)

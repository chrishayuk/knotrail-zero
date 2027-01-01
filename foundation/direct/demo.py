"""Unpack two historical proof streams. No model or solver in the viewer."""

from results4 import *


def done(s):
    b = {}
    for i, c in enumerate(s):
        x = int(c)
        y = sum(a == x for a, _ in b)
        assert 0 <= x < 7 and y < 6
        b[x, y] = i % 2
        for u, v in [(0, 1), (1, 0), (1, 1), (1, -1)]:
            if any(
                all(b.get((x + u * j, y + v * j)) == i % 2 for j in range(-h, 4 - h))
                for h in range(4)
            ):
                assert i + 1 == len(s)
                return i % 2
    return 2 if len(s) == 42 else None


def decode(i, col):
    p, records = get("proof")[i]
    stream, y = records[col]
    root = "".join(str(m) for m in bytes.fromhex(p))
    choices = iter(bytes.fromhex(stream))
    moves = {}

    def walk(path):
        s = root + path
        end = done(s)
        if end != None:
            return end == len(root) % 2, path
        if len(path) % 2 == 0:
            a = str(next(choices))
            moves[path] = a
            return walk(path + a)
        for c in "0123456":
            if s.count(c) < 6:
                win, line = walk(path + c)
                if not win:
                    return False, line
        return True, line

    ok, line = walk("")
    assert ok == bool(y) and next(choices, None) == None
    return dict(root=root, line=line, moves=moves if ok else {}, win=ok)


def page():
    pairs = {}
    for i, cols in [(60, [0, 1]), (37, [0, 5])]:
        a, b = [decode(i, c) for c in cols]
        assert a["win"] != b["win"]
        other, ref = (a, b) if a["win"] else (b, a)
        line = ""
        while done(other["root"] + line) == None:
            if len(line) % 2 == 0:
                line += other["moves"][line]
            else:
                j = len(line)
                c = ref["line"][j] if j < len(ref["line"]) else "0"
                line += (
                    c
                    if (other["root"] + line).count(c) < 6
                    else next(
                        k for k in "0123456" if (other["root"] + line).count(k) < 6
                    )
                )
        assert done(other["root"] + line) == len(other["root"]) % 2
        other["line"] = line
        pairs[i] = [a, b]
        print(i, a["line"], b["line"])
    return (
        (r.parent / "viewer.in")
        .read_text()
        .replace("DATA_HERE", json.dumps(pairs, separators=(",", ":")))
    )


if __name__ == "__main__":
    dest = r.parent / "TwoPaths.html"
    data = page()
    if dest.exists():
        assert dest.read_text() == data
    else:
        dest.write_text(data)

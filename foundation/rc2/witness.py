"""Decode strategy streams independently into a legal reply tree. No solver used."""

from results import *

doc = get("c-proof.gz")
root, bank = doc["rows"][33]


def board(line):
    b = [[] for _ in range(7)]
    result = None
    for t, c in enumerate(line):
        assert result == None
        x = int(c) - 1
        y = len(b[x])
        side = t % 2
        assert 0 <= x <= 6 and y < 6
        b[x].append(side)
        for dx, dy in ((0, 1), (1, 0), (1, -1), (1, 1)):
            for shift in range(-3, 1):
                if all(
                    0 <= x + i * dx <= 6
                    and 0 <= y + i * dy < len(b[x + i * dx])
                    and b[x + i * dx][y + i * dy] == side
                    for i in range(shift, shift + 4)
                ):
                    result = side
        if result is None and t == 41:
            result = 2
    return result, [str(k + 1) for k, v in enumerate(b) if len(v) < 6]


initial = "".join(str(m + 1) for m in bytes.fromhex(root))


def unpack(arm):
    text, value = bank[doc["aliases"][5][arm]]
    it = iter(bytes.fromhex(text))
    tree = {}

    def visit(line):
        z, legal = board(initial + line)
        if z != None:
            return None if z == 1 else line
        if len(line) % 2 == 0:
            c = str(next(it) + 1)
            assert c in legal
            tree[line] = c
            return visit(line + c)
        for c in legal:
            fail = visit(line + c)
            if fail:
                return fail
        return None

    fail = visit("")
    assert int(fail is None) == value and next(it, None) == None
    return fail, tree


loss, old = unpack("A")
success, tree = unpack("select")
assert tree[""] == old[""] == "5" and not success and loss
assert [
    p for p, a in old.items() if p in tree and a != tree[p] and loss.startswith(p)
] == [loss[:2]]
rescue = loss[:2] + tree[loss[:2]]
while board(initial + rescue)[0] == None:
    opts = board(initial + rescue)[1]
    rescue += tree[rescue] if len(rescue) % 2 == 0 else opts[0]
data = dict(start=initial, loss=loss, rescue=rescue, tree=tree)
print(initial, loss, rescue, board(initial + loss), len(tree))
(p / "OneMove.html").write_text(
    (p / "OneMove.in")
    .read_text()
    .replace("DATA_HERE", json.dumps(data, separators=(",", ":")))
)

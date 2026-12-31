"""Only current-column tests and a direct dispatch on a received reply."""


def index_program(program):
    table = [[0] * 128 for _ in range(7)]
    for i, (tests, _, _, _) in enumerate(program["rules"]):
        for col, clauses in enumerate(tests):
            for lo, hi in clauses:
                for value in range(lo, hi + 1):
                    table[col][value] |= 1 << i
    return table


def recognise(index, p):
    cells = [1] * 7
    turn = len(p) % 2
    for j, c in enumerate(map(int, p)):
        cells[c] = cells[c] * 2 + int(j % 2 == turn)
    hits = []
    for reflected in (False, True):
        flags = -1
        for i, row in enumerate(index):
            flags &= row[cells[6 - i if reflected else i]]
        while flags:
            low = flags & -flags
            hits.append((low.bit_length() - 1, reflected))
            flags -= low
    return hits


def file(x, mirror):
    return 6 - x if mirror else x


def choose_step(prog, hits, base, z, mask, mode):
    if mode == "base" or mask & 128:
        return base, None
    bans = set()
    for i, r in hits:
        _, node, deny, quiet = prog["rules"][i]
        if mode == "quiet" and not quiet or mode == "force" and quiet:
            continue
        if deny >= 0:
            bans.add(file(deny, r))
        else:
            m = file(prog["strategy"][node][0], r)
            return m, None if mode == "repeat" else (node, r)
    if base in bans:
        safe = [i for i in [3, 2, 4, 1, 5, 0, 6] if mask >> i & 1 and i not in bans]
        if safe:
            return max(safe, key=z.__getitem__), None
    return base, None


def follow(prog, token, reply):
    node, r = token
    target = prog["strategy"][node][1][file(reply, r)]
    assert target >= 0
    return file(prog["strategy"][target][0], r), (target, r)

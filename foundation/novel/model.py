"""Execute the reopened scalar action comparison without continuations."""

from game import direct, empty, moves, obs


def utility(spec, x):
    return sum(b * (x[i] if j < 0 else x[i] * x[j]) for i, j, b in spec)


def proposal(s, spec, restrict=False):
    if not spec:
        return direct(s)
    options = moves(s)
    if len(options) == 1:
        return options[0]
    a = direct(s)
    allowed = (a, direct(s, 0)) if restrict else options
    return max(
        (
            (utility(spec, x), m == a, -m, m)
            for m, x in zip(options, obs(s))
            if m in allowed
        )
    )[-1]


def layer(s):
    return (empty(s) - 1) // 2


def choose(s, chain):
    i = layer(s)
    if i < 0 or i >= len(chain) or not chain[i]:
        return direct(s)
    return proposal(s, chain[i])


def ports(s, m):
    a, b = direct(s), direct(s, 0)
    return [int(a != b), int(m == b), int(m not in (a, b))]


def decision(s, chain):
    i = layer(s)
    if i < 0 or i >= len(chain) or not chain[i]:
        return direct(s)
    spec = chain[i]
    if isinstance(spec, dict):
        if "restrict" in spec:
            return proposal(s, spec["restrict"], True)
        m = proposal(s, spec["candidate"])
        v = ports(s, m)
        guard, t, f = spec["wiring"]
        return m if v[t if v[guard] else f] else direct(s)
    return proposal(s, spec)

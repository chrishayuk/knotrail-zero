"""Only replayed, policy-consistent terminal evidence may authorize a switch."""

from paths import action, parents, digest, objective, choose, context, moves
from players import Random, vote, advance, outcome

# The game adapter and both ordered VALUE artifacts are part of the contract.
POLICY = digest(
    dict(revisions=parents, adapter="foundation/othello@d530e6ec", VALUE=[1, 0])
)


def scope(p):
    return digest([POLICY, objective, bytes(p).hex()])


def investigate(s, p, arm, policy, tape):
    rng = Random(tape)
    line = []
    side = 1
    while legal := moves("o", s):
        if side == 1:
            m = action(s, p, arm)
        elif len(legal) == 1:
            m = legal[0]
        elif policy == "value":
            m = choose("o", s, p, 0)
        else:
            pair = rng.sample(legal, 2)
            m = (
                pair[0]
                if policy is None
                else pair[vote(policy, context("o", s, p, pair))]
            )
        line.append(m)
        p += (m,)
        s = advance("o", s, m)
        side = -side
    return [side * outcome("o", s), bytes(line).hex()]


def verify(s, p, arm, trace):
    claimed, stream = trace
    side = 1
    for m in bytes.fromhex(stream):
        if m not in moves("o", s) or (side == 1 and m != action(s, p, arm)):
            raise ValueError("off-policy or illegal move")
        p += (m,)
        s = advance("o", s, m)
        side = -side
    if moves("o", s) or claimed != side * outcome("o", s):
        raise ValueError("incomplete or incorrect terminal evidence")
    return claimed


def grant(root, p, binding, a, b):
    if binding != scope(p):
        raise ValueError("mismatched evidence scope")
    return verify(root, p, 0, a) <= 0 and verify(root, p, 1, b) == 1


def run(root, p, binding, policy, tapes):
    attempts = []
    for tape in tapes:
        a = investigate(root, p, 0, policy, tape)
        b = None if a[0] > 0 else investigate(root, p, 1, policy, tape)
        attempts.append([a, b])
        if b and b[0] > 0:
            if not grant(root, p, binding, a, b):
                raise ValueError("rejected switch")
            break
    return attempts

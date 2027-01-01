"""Bounded accumulation over a finite set, with explicit convergence."""


def closure(initial, derive, domain):
    assert initial & ~domain == 0
    levels = [initial]
    for _ in range(domain.bit_count() + 1):
        proposed = derive(levels[-1])
        assert proposed & ~domain == 0
        extended = proposed | levels[-1]
        if extended == levels[-1]:
            return levels
        levels.append(extended)
    raise AssertionError("non-monotone execution")

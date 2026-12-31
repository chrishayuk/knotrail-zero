"""One decision per episode. The caller must keep the selected policy fixed."""


def choose_path(scores):
    """One sum of equal-count win/draw/loss scores per path, incumbent first."""
    return max(range(len(scores)), key=scores.__getitem__)


def protected_vote(challenge, incumbent_sum, samples):
    """Require at least one witnessed non-win before changing a whole policy."""
    return int(challenge and incumbent_sum < samples)

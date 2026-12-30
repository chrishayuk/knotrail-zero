"""Frozen proposal, pre-read routing and search-free judgement."""

from ledger import out
from queries import Address, from_batch, pairs
import json
import numpy as np
from functools import lru_cache

names = [
    "proposal",
    "local",
    "global",
    "random",
    "route",
    "decline",
    "uncertain",
    "lottery",
    "prior",
    "compiled",
    "always_swap",
    "located",
    "chain",
    "nojudge",
]


@lru_cache(None)
def model(task, k):
    return json.loads((out / f"{task}-{k}.json").read_text())


def context(q, cuts):
    # Only the leading margin and votes already produced by the proposal.
    h = q.heads.astype(float)
    x = np.minimum(4, q.gap / (cuts[1] + 1e-8))
    return np.column_stack(
        (
            np.ones(len(x)),
            x,
            x * x,
            h,
            h * x[:, None],
            h[:, 0] * h[:, 1],
            h[:, 0] * h[:, 2],
            h[:, 1] * h[:, 2],
            q.gap[:, None] <= np.asarray(cuts),
        )
    )


def random_keys(q):
    # Stable across batches. No inspection of any unpurchased activation.
    x = (
        q.gap.astype("<f8").view("<u8")
        ^ (q.moves[:, 0].astype(np.uint64) << 16)
        ^ q.moves[:, 1].astype(np.uint64)
    )

    def mix(x):
        x = (x ^ (x >> 30)) * np.uint64(0xBF58476D1CE4E5B9)
        x = (x ^ (x >> 27)) * np.uint64(0x94D049BB133111EB)
        return (x ^ (x >> 31)).astype(float) / 2**64

    return mix(x + 686030), mix(x + 686031)


def stage(q, cfg):
    z = context(q, cfg["cuts"])
    risk, better, prior = (z @ np.array(cfg["cheap"])).T
    prior = prior > 0
    est = z @ np.array(cfg["value"])
    route = est.argmax(1)
    return risk, better, prior, est, route


def payload(q, cfg, which, mask=None):
    pack = cfg["packs"][which]
    if mask is None:
        mask = np.ones(len(q.gap), bool)
    x = q.ask(pack["rules"], mask).astype(float) / 64
    return x @ np.array(pack["w"]) + context(q, cfg["cuts"])[mask] @ np.array(
        pack["bias"]
    )


def menu(q, cfg):
    risk, better, prior, est, route = stage(q, cfg)
    value = est.max(1)
    rand, coin = random_keys(q)
    fixed = np.zeros(len(route), int)
    choices = dict(
        proposal=fixed - 1,
        local=fixed,
        global_count=fixed + 1,
        random=np.minimum(3, (coin * 4).astype(int)),
        route=route,
        decline=np.where(value > 0, route, -1),
        uncertain=np.where(q.gap <= cfg["margin"], route, -1),
        lottery=np.where(rand < cfg["share"], route, -1),
        prior=fixed - 1,
        compiled=fixed + 4,
        always_swap=fixed - 1,
        located=fixed + 2,
        chain=fixed + 3,
        nojudge=route,
    )
    choices["global"] = choices.pop("global_count")
    return choices, prior, risk, better, est


def action(q, cfg, arm):
    """Online execution. Read only the chosen pack on admitted rows."""
    choices, prior, *_ = menu(q, cfg)
    if arm == "proposal":
        return np.zeros(len(prior), bool)
    if arm == "always_swap":
        return np.ones(len(prior), bool)
    answer = prior.copy()
    for j in range(5):
        use = choices[arm] == j
        if use.any():
            cut = 0 if arm == "nojudge" else cfg["packs"][j]["cut"]
            answer[use] = payload(q, cfg, j, use) > cut
    return answer


def panel(q, cfg):
    # Evaluation cache only. Each arm's route is fixed first.
    choices, prior, risk, better, est = menu(q, cfg)
    banks = cfg["packs"]
    tests = q.ask([r for pack in banks for r in pack["rules"]]).reshape(
        len(prior), 5, 24
    )
    raw = np.einsum("ijk,jk->ij", tests, np.array([r["w"] for r in banks])) / 64
    raw += context(q, cfg["cuts"]) @ np.array([r["bias"] for r in banks]).T
    swaps = raw > np.array([r["cut"] for r in banks])
    at = np.arange(len(prior))
    votes = {a: np.where(j < 0, prior, swaps[at, j]) for a, j in choices.items()}
    votes["proposal"] = np.zeros_like(prior)
    votes["always_swap"] = np.ones_like(prior)
    votes["nojudge"] = raw[at, choices["route"]] > 0
    return votes, choices, swaps, risk, better, est


class Player(Address):
    def predictions(self, k):
        ab = pairs(self)
        votes = panel(from_batch(self), model("mixed", k))[0]
        v = np.zeros((len(names), len(self.moves)))
        for i, name in enumerate(names):
            v[i, ab[np.arange(len(ab)), votes[name].astype(int)]] = 1
        return v

"""Retrospective identity check. The certificate search never selected a candidate."""

from measure import load

certified = sorted({(d["k"], d["node"]) for d in load("certificates.json.gz")})
offered = refitted = parent = 0
for k, node in certified:
    old = load(f"run-{k}-D-32.json.gz")[-1]["terms"]
    j = next(i for i, row in enumerate(old) if row[0] == node)
    d = load(f"bridge/{(k - 1) % 12}-reuse.gz")
    assert d["source"] == k
    start = d["history"][0]["terms"]
    assert [t[1:4] for t in start] == [t[1:4] for t in old]
    tag = old[j][1:4]
    offered += tag in [p + [g] for p, g in zip(d["pairs"], d["gates"], strict=True)]
    new = d["history"][-1]["terms"][len(start) :]
    refitted += any(t[1:4] == tag and t[5] for t in new)
    parent += any(t[3] == j and t[5] for t in new)
print(
    "distinct, offered, directly refitted, directly gated a new term",
    len(certified),
    offered,
    refitted,
    parent,
)
assert (len(certified), offered, refitted, parent) == (14, 14, 0, 0)

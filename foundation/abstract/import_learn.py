"""Run Learn's two actual independent checks on the published experimental graph."""

from archive import *
import hashlib

k = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(k), str(k.parent / "justify")]
from verifier import certificate
from verify import certify

f = k / "results/deep_graph.json"
graph = json.loads(f.read_text())
plan = graph["plan"]
assert plan == [dict(op="Subtract", arg=a) for a in range(2)]
clauses = []
for i in certify(plan, graph["rules"], 7, 6):
    term = graph["rules"][i]["tests"]
    assert certificate(term) and len(term) == 3 and all(a[2] == 1 for a in term)
    for j in range(3):
        assert not certificate(term[:j] + term[j + 1 :])
    clauses.append([graph["ids"][i], term])
assert len(clauses) == 13
record(
    "learn",
    dict(
        plan=plan,
        pin=graph["pin"],
        sha256=hashlib.sha256(f.read_bytes()).hexdigest(),
        clauses=clauses,
    ),
)
print([i for i, t in clauses])

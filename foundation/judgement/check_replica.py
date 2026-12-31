"""Reconstruct origins, Learn gates, scores and grants from the sealed teaching records."""

from judge_data import g, out, lab, training, np
from foundation.judgement.new_fits import stages, generate_roots, histories, freeze
from foundation.judgement.verify import scalar, audit
from foundation.judgement.fit import fit, fit_head, compare_pairs
from foundation.judgement.replicate import checks, exams, summary
from foundation.judgement.panels import starts
import check_ancestry as verifier
from pathlib import Path
import subprocess
import tempfile
import sys
from world import key, replay


def check(online):
    assert freeze() == g.load(out / "frozen.json")
    if online:
        for seq, k in [(starts(), "exam"), (generate_roots(), "")]:
            for name, roots in seq:
                assert roots == [r for r, _ in g.load(out / f"{k}{name}.gz")]
    verifier.lab = lab
    for h in histories:
        m = g.load(out / f"suffix{h}.gz")

        def engine(data, info, k):
            return verifier.verify_worker(data, info, k, m["nodes"][k], online)

        assert stages(g.load(out / f"teach{h}.gz"), engine) == m
        models = g.load(out / f"fit{h}.gz")
        for arm, model in models.items():
            rec = training(h, arm)
            assert g.digest(rec) == model["data"]
            x = np.asarray([r[3] for r in rec])
            y = np.asarray([r[4] for r in rec])
            w = fit_head("rank", x, y, compare_pairs(rec, h))
            assert np.allclose(model["heads"]["rank"], w, atol=1e-12, rtol=0)
            if online:
                assert fit(h, arm)[0] == model
        print("verified history", h, flush=True)
    paths = {}
    roots = set()
    count = 0
    for panel in [exams(True)] + [g.load(out / f"teach{h}.gz") for h in histories]:
        n, rec = audit(panel)
        assert paths.keys().isdisjoint(rec)
        paths.update(rec)
        count += n
        for root, _ in panel:
            ident = key("o", replay("o", bytes.fromhex(root)))
            assert ident not in roots
            roots.add(ident)
    for root, _ in exams(False):
        assert key("o", replay("o", bytes.fromhex(root))) not in roots
    with tempfile.TemporaryDirectory() as d:
        exe = Path(d) / "audit"
        subprocess.run(
            ["rustc", "--edition=2021", "-O", "foundation/cup/audit.rs", "-o", exe],
            check=True,
        )
        checked = subprocess.check_output(
            [exe], input="".join("o " + p + "\n" for p in paths), text=True
        )
        assert list(map(int, checked.split())) == list(paths.values())
    batches = 0
    for name, repeat, refit in checks:
        test = exams(repeat)
        data = g.load(out / f"{name}.gz")
        assert g.digest(test) == data["roots"] and summary(data) == g.load(
            out / f"{name}.json"
        )
        for j, h in enumerate(histories if refit else range(6)):
            for k in range(32):
                scalar(test[16 * k : 16 * k + 16], h, data["grid"][j][k]["full-25"])
                batches += 1
        print(name, "primary rankings verified", flush=True)
    g.write(
        out / "replica_checks.json",
        dict(
            roots=len(roots),
            records=count,
            terminal=len(paths),
            batches=batches,
            restored_gates=sum(
                len(g.load(out / f"suffix{h}.gz")["nodes"]) for h in histories
            ),
        ),
    )


if __name__ == "__main__":
    check("--offline" not in sys.argv)

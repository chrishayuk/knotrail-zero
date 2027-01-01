"""Assemble compact receipts without binaries, private databases or inference dependencies."""

from zipfile import ZipFile, ZipInfo
from qualification import (
    check_seal,
    canonical,
    frozen,
    methods,
    digest,
    load,
    write,
    lab,
    names,
    Path,
)
from resume import verify, tasks, panels
from measure import report


def pack():
    check_seal()
    state = load(lab / "resume-state.json")
    assert set(state) == set(tasks)
    verify(lab, load(lab / "resume-inputs.json"))
    for receipt in state.values():
        verify(lab, receipt)
    directory = Path(__file__).parent / "results"
    seal = load(lab / "sealed.json")
    fits = {name: load(lab / name) for name in seal}
    write(directory / "exports.gz", fits)
    with ZipFile(lab / "lessons.zip", "w") as z:
        for name in sorted(load(lab / "resume-inputs.json")):
            if name.endswith(".gz"):
                z.writestr(ZipInfo(name), (lab / name).read_bytes())
        assert len(z.namelist()) == 288
    target = directory / "lessons.zip"
    if target.exists():
        assert target.read_bytes() == (lab / "lessons.zip").read_bytes()
    else:
        (lab / "lessons.zip").replace(target)
    for panel in panels:
        g = panel[0]
        roots = load(lab / f"{panel}-panel.json")
        outcomes = load(lab / f"{panel}-outcomes.gz")
        players = dict(base=dict(game=names[g], entries=[]), alternative=None)
        all_proofs = {}

        def record(model, expected):
            key = digest(
                [canonical(model) if model != "root-only" else model, roots["ends"]]
            )
            if key not in all_proofs:
                all_proofs[key] = load(lab / f"{g}-{key}.proof.gz")
            assert [
                j for j, (flag, _) in enumerate(all_proofs[key]) if flag
            ] == expected
            return key

        proof_map = {m: record(p, outcomes[m]) for m, p in players.items()}
        proof_map["first"] = record("root-only", outcomes["first"])

        def series(name, models, steps):
            proof_map[name] = [
                record(m, sorted(t["held"] + t["acquired"] + t["recovered"]))
                for m, t in zip(models, steps, strict=True)
            ]

        for h in range(6):
            for method in methods:
                k = method + str(h)
                models = load(frozen(g, h, method))["programs"]
                players[k] = models[-1]
                series(k, models[1:], outcomes[k])
            k = "conjunction" + str(h)
            players[k] = [players[m + str(h)] for m in ("incremental", "refute")]
            series(k, [players[k]], outcomes[k])
        for h in range(3, 6):
            key = g + str(h)
            for mode, item in load(lab / "prior-frozen.json")[key]["modes"].items():
                series(
                    key + "-" + mode,
                    [item["program"]],
                    [load(lab / "prior-report.gz")[key + "-" + panel[1]][mode]],
                )
        game_map = {k: digest(canonical(p)) for k, p in players.items()}
        matches = {}
        for rival in ("direct", "arena" if g == "c" else "uct300"):
            data = load(lab / f"{panel}-{rival}.json")
            assert set(data) == set(game_map)
            records = {}
            for k, ident in game_map.items():
                if ident not in records:
                    records[ident] = [
                        load(lab / f"{panel}-{rival}-{ident}-{i}.game")["pair"]
                        for i in range(128)
                    ]
                assert data[k]["pairs"] == [
                    50 + 25 * sum(v for _, v in pair) for pair in records[ident]
                ]
            matches[rival] = dict(records=records, scores=data)
        write(
            directory / f"{panel}.gz",
            dict(
                roots=roots,
                proofs=all_proofs,
                proof_map=proof_map,
                game_map=game_map,
                matches=matches,
                outcomes=outcomes,
                signals=load(lab / f"{panel}-diagnosis.gz"),
                optimal=load(lab / f"{panel}-avoidable.gz"),
            ),
        )
    write(directory / "summary.gz", report())
    for name in (
        "example.json",
        "screen.json",
        "resume-inputs.json",
        "prior-frozen.json",
        "prior-report.gz",
    ):
        write(directory / name, load(lab / name))


if __name__ == "__main__":
    pack()

"""Independent replay without using the learning or player libraries."""

from results import *
import subprocess

scratch = Path("work/rc2")
scratch.mkdir(parents=True, exist_ok=True)


def audit(g):
    exe = scratch / (g + "-check")
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            p / "cscan.rs" if g == "c" else p.parent / "novel/independent.rs",
            "-o",
            exe,
        ],
        check=True,
    )
    counts = {}
    lines = []

    def send(k):
        if not lines:
            return
        part = json.loads(
            subprocess.check_output([exe], text=True, input="\n".join(lines) + "\n")
        )
        x = counts.setdefault(k, [0, 0])
        x[0] += part[1]
        x[1] += part[2]
        lines.clear()

    def trace(t, seat):
        lines.append(f"G {t[0]} {t[1]*(-1)**seat}")

    def labels(ps, tape, paired=False):
        for path, row in zip(ps, tape, strict=True):
            lines.append("R " + path)
            for actions in row if paired else [row]:
                assert len(set(t[0][:2] for t in actions)) == len(actions)
                for seq, v in actions:
                    lines.append(f'{"L" if g=="o" else "G"} {seq} {v}')

    frozen = get(g + "-frozen.gz")
    for h in range(6):
        info = get(f"{g}-fit{h}.gz")
        assert info["pin"] == frozen["pins"][h]
        assert info["records"][-1]["definition"]["bank"] == frozen["fits"][h]
        training = get(f"{g}-train{h}.gz")
        for arm, v in info["data"]["log"].items():
            assert info["data"]["totals"][arm] == [
                sum(t[1] for pair in v for t in pair),
                -sum(t[2] for pair in v for t in pair),
            ]
            for path, pair in zip(training["private"], v, strict=True):
                lines.append("R " + path)
                for j, t in enumerate(pair):
                    trace(t, j % 2)
        send("private")
        if g == "c":
            for j, ps in enumerate(training["bands"]):
                labels(ps, get(f"c-lines{h}-{j}.gz"))
                send("train")
            for k, v in get(f"c-refit{h}.gz").items():
                labels(training["bands"][int(k[-1])][:1024], v)
            send("feedback")
        else:
            for kind in ("train", "check"):
                labels(training[kind], get(f"o-{kind}-lines{h}.gz"), True)
                send(kind)
            labels(training["train"], get(f"o-refit{h}.gz"))
            send("feedback")
            for path, tape, z in get(f"o-confirm{h}.gz"):
                labels([path], [tape])
            send("followup")
            for j in range(3):
                for path, rec in zip(
                    get(f"o-test{j}.gz"), get(f"o-exam{j}-{h}.gz"), strict=True
                ):
                    lines.append("R " + path)
                    for a, pair in rec.items():
                        for seat, t in enumerate(pair):
                            trace(t, seat)
                            if a.endswith("1"):
                                assert t[2] <= 1
                            if a.startswith("reset-"):
                                x, y = t[0], rec[a[6:]][seat][0]

                                def hand(v):
                                    n = 60 - len(path) // 2
                                    j = 0
                                    while n > 16 and j < len(v):
                                        n -= v[j : j + 2] != "40"
                                        j += 2
                                    return v[:j]

                                assert hand(x) == hand(y)
                send("games")
    if g == "o":
        starts = get("guided.gz")
        for j, us in enumerate([2000, 5000]):
            for i in range(0, 64, 8):
                for offset, (path, order, rows) in enumerate(get(f"g-{us}-{i}.gz")):
                    assert path == starts[j * 64 + i + offset]
                    lines.append("R " + path)
                    for a, pair in rows.items():
                        for seat, t in enumerate(pair):
                            trace(t, seat)
                            assert len(t[2]) * 2 == len(t[0])
                            for k, (sims, calls, cpu) in enumerate(t[2]):
                                if t[0][2 * k : 2 * k + 2] == "40":
                                    assert sims == calls == cpu == 0
                                    continue
                                if k % 2 != seat:
                                    assert sims >= 2 and calls == 0
                                elif a == "6":
                                    assert sims == 0 and calls == 1
                                elif a != "5":
                                    assert sims >= 2
            send("guided")
    else:
        for j in range(2):
            starts = get(f"c-test{j}.gz")
            for i in range(0, 256, 16):
                rows = get(f"c-exam{j}-{i}.gz")
                for path, panel in zip(starts[i : i + 16], rows, strict=True):
                    lines.append("R " + path)
                    for v in panel:
                        for pair in v:
                            for seat, t in enumerate(pair):
                                trace(t, seat)
                send("games")
        for path, row in get("c-proof.gz")["rows"]:
            lines.append("R " + path)
            for seq, y in row:
                if seq is not None:
                    lines.append(f"T {seq} {y}")
        send("proof")
    put(f"{g}-audit.json", counts)
    print(g, counts)


for g in sys.argv[1:] or ["o", "c"]:
    audit(g)

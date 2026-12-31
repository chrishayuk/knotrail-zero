from teach import panel, out, g
from control_metrics import report, frozen, screen

if __name__ == "__main__":
    models = frozen()
    assert screen(g.load(out / "panel6.gz"), models) == g.load(out / "private.json")
    result = report(panel(7), panel(8), models)
    g.write(out / "exam.json", result)
    print(result["source"]["panels"][-1]["contrasts"]["learn"])

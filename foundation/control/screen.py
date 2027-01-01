from teach import panel, out, g
from control_metrics import screen, frozen

if __name__ == "__main__":
    models = frozen()
    q = screen(panel(6), models)
    g.write(out / "private.json", q)
    print("private admission", q["qualified"])

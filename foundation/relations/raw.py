import base
from train import data
from native import player, V, basepin

with player(V / "museum", basepin()) as (f, _, _):
    for h in range(6):
        base.save(f"moves{h}", [f(p, None) for p, z in data(h)])

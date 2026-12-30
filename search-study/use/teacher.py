from base import execute

for k in range(3):
    rows = execute(f"train-{k}.gz", "teacher", k)
    assert len({r.split()[0] for r in rows}) == 128
    print(k, len(rows), flush=True)

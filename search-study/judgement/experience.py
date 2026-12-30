from journal import cache

for k in range(3):
    rows = cache(f"experience-{k}.gz", "teacher", k)
    assert set(int(row.split()[0]) for row in rows) == set(range(192))
    assert all(sum(map(int, row.split()[5::2])) == 511 for row in rows)
    print(k, len(rows), flush=True)

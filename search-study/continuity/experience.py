from common import cached

for k in range(3):
    data = cached(f"teach-{k}.gz", "teacher", k)
    assert len(set(line.split()[0] for line in data)) == 128
    print(k, len(data), flush=True)

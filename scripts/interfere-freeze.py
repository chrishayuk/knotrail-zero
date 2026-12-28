"""Seal the learned rules before any new qualification draws."""
from hashlib import file_digest
from pathlib import Path
from secrets import randbits
from sys import argv
from frozen import check

out, work = map(Path,argv[1:])
past = [Path('results')/m for m in ['achievable','realise','handoff','handoff-replica','accumulate','behaviour']]
paths = [p/'freeze.sha256' for p in past]
paths += [past[-2]/'players.sha256', past[-2]/'inputs.sha256', past[-3]/'calibration.sha256']
for p in paths:
    check(p)
assert (work/'mask').stat().st_size == 7_093_970*16
with (work/'mask').open('rb') as f:
    (out/'mask.sha256').write_text(file_digest(f,'sha256').hexdigest()+'  mask\n')
paths.extend([Path('scripts/interfere-map.py'),Path('scripts/interfere-freeze.py'),
              Path('Cargo.lock'),Path('Cargo.toml'),*Path('src').rglob('*.rs'),
              *[p/'streams.txt' for p in past],out/'protocol.md',out/'mask.sha256',out/'scratch.sha256',
              out/'trace-summary.txt'])
for s in [101,102,103,1,2,3]:
    for kind in ['fit','map','lock','fixed','oracle','labels']:
        paths.append(out/f'{kind}-{s}.txt')
    paths.append(out/f'trace-{s}.txt.xz')
    for kind,size in [('fit',21),('lock',10)]:
        data=(out/f'{kind}-{s}.txt').read_text().splitlines()[1:]
        assert len(data)==size
        for line in data:
            assert line.split()[6]=='0'
            paths.append(out/'rules'/f'{s}-{line.split()[0]}.txt')
    for kind in ['tables','patches','trials']:
        paths.append(past[-1]/f'{kind}-{s}.txt')
    assert len((out/f'map-{s}.txt').read_text().splitlines())==len((out/f'fixed-{s}.txt').read_text().splitlines())
with (out/'freeze.sha256').open('x') as ledger:
    for p in sorted(set(paths)):
        with p.open('rb') as f:
            ledger.write(f"{file_digest(f,'sha256').hexdigest()}  {p}\n")
spent = {v for p in past for v in (p/'streams.txt').read_text().split()}
with (out/'streams.txt').open('x') as f:
    for i in range(4):
        key=str(randbits(60))
        assert key not in spent
        f.write(key+'\n')
        spent.add(key)

"""Build the offline inspection page using training witnesses and panel sums."""
from collections import defaultdict
from pathlib import Path
from sys import argv
import json
import lzma

out=Path(argv[1]) if len(argv)>1 else Path('results/interfere')
data={}
for s in [101,102,103,1,2,3]:
    states={}
    pairs=defaultdict(dict)
    with lzma.open(out/f'trace-{s}.txt.xz','rt') as f:
        next(f)
        for line in f:
            if line.startswith('trial '):
                break
            i,m,t,k,c=map(int,line.split())
            assert not m&t
            cells=''.join(str(((m>>j)&1)+2*((t>>j)&1)) for j in range(48) if j%8<7)
            states[i]=[cells,k,c]
        for line in f:
            if line.startswith('trial '):
                break
        for line in f:
            j,r,g,turn,i,c,a,b,br,rev=map(int,line.split())
            if br:
                cells,k,addr=states[i]
                assert addr==c and a//6!=b//6
                pairs[j,c].setdefault(g,[cells,k,r,turn,1+a//6,1+b//6,rev])
    table={}
    for line in (out/f'audit-{s}.txt').read_text().splitlines()[1:]:
        m,p,w,k,g,l,*_=line.split()
        t=table.setdefault(m,[0,0,0])
        t[1]+=int(g)
        t[2]+=int(l)
    for tag in ['fit','lock']:
        for row in (out/f'{tag}-{s}.txt').read_text().splitlines()[1:]:
            r=row.split()
            table[r[0]][0]=int(r[5])
    examples=[]
    for line in (out/f'map-{s}.txt').read_text().splitlines()[1:]:
        j,_,_,_,gain,loss,_,_,strong,*_=map(int,line.split())
        if strong:
            addr=min(k for (i,k),v in pairs.items() if i==j and len(v)==2)
            vs=pairs[j,addr]
            examples.append([j,addr,gain,loss,vs[1],vs[0]])
    data[s]=[examples,table]
assert sum(len(x[0]) for x in data.values())==1526
page=Path('scripts/interfere-view.html').read_text()
(out/'explorer.html').write_text(page.replace('/*DATA*/',json.dumps(data,separators=(',',':'))))

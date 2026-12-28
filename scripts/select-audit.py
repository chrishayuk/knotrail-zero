"""Audit the study and reproduce the tables without opening any examination boards."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import mean
import sys

root=Path(sys.argv[1]) if len(sys.argv)>1 else Path("results/select")
seeds=[101,102,103,1,2,3]
def rows(name,path=root):
    with (path/(name+'.txt')).open() as f:
        next(f)
        for line in f:
            yield line.split()
def check(manifest,previous=False):
    for line in manifest.read_text().splitlines():
        digest,path=line.split(maxsplit=1)
        file=Path(path)
        if previous and sha256(file.read_bytes()).hexdigest()!=digest and (Path('results/select/previous')/file.name).exists():
            file=Path('results/select/previous')/file.name
        if not previous and file.parent.name=='select' and sha256(file.read_bytes()).hexdigest()!=digest:
            file=Path('results/generalise/previous')/file.name
        assert sha256(file.read_bytes()).hexdigest()==digest,file
check(Path('results/specialise/freeze.sha256'),True)
if (root/'freeze.sha256').is_file():
    check(root/'freeze.sha256')

def total(records):
    return [sum(v) for v in zip(*records)]
swap={(int(s),m):list(map(int,r)) for s,m,*r in rows('swap')}
assert len(swap)==42
for m in ['start','expanded','fallback','new_only','current','zero','one']:
    print('swap',m,total(swap[s,m] for s in seeds))
loss=list(rows('loss'))
print('lost',len(loss),'later expert',sum(int(r[3])>=2 for r in loss),'later ply',sum(r[1]!='0' for r in loss))
print('recoveries by fallback, new_only',Counter((a,b) for *_,a,b in loss))
counts=Counter()
for s in seeds:
    assert swap[s,'start']==swap[s,'expanded']
    assert sum(int(r[0])==s for r in loss)==swap[s,'current'][2]
    study=list(rows(f'study-{s}'))
    effort=list(rows(f'evidence-{s}'))
    gates=list(rows(f'gates-{s}'))
    assert (len(study),len(effort),len(gates))==(500,500,360)
    best=(int(study[0][10]),)*2
    rev=0
    for j,(trial,cost) in enumerate(zip(study,effort),1):
        g,boards,disputes,n,u,a,later,multi,calls,panel,old,kept,added,revision=map(int,trial[:14])
        t,uc,ac,un,an,same=map(int,cost)
        assert j==g==t and n==64 and un<=u<=n and an<=a<=n and same<=later<=a and multi<=a
        assert calls==ac and uc<=ac and 100*kept>=95*old
        counts.update(dict(boards=boards,disputes=disputes,probes=n,uniform=u,active=a,later=later,multi=multi,uniform_calls=uc,active_calls=ac,uniform_useful=un,active_useful=an,same=same))
        if j%25==0:
            for gg,margin,carry,k,b in gates[18*(g//25-1):18*(g//25)]:
                assert int(gg)==g
                k,b=int(k),int(b)
                if k*100>=old*95 and (k+b,k)>best:
                    best=(k+b,k)
                    rev=g
            rule=(root/f'rules/{s}-{g}-guard.txt').read_text().splitlines()
            assert list(map(float,rule[0].split()[1:]))==list(map(float,trial[-2:]))
            if rev:
                assert rule[1]==(root/f'rules/{s}-{rev}-set.txt').read_text().splitlines()[1]
        assert best==(kept+added,kept) and rev==revision
    print('internal',s,old,kept,added,rev,trial[-2:])
print('training',dict(counts))
print('internal pooled',total([int(r[i]) for i in (10,11,12)] for s in seeds for r in rows(f'study-{s}') if r[0]=='500'))

prior={(int(s),int(g)):r for s,g,m,*r in rows('matches',Path('results/specialise')) if m=='teacher'}
games={}
for s,m,key,w,d,l,t,changes,transitions in rows('matches'):
    assert int(w)+int(d)+int(l)==4802 and int(changes)<=int(transitions)
    if m in ('old','now'):
        assert prior[int(s),100 if m=='old' else 500][:4]==[key,w,d,l]
    games[int(s),m]=[(int(w)+int(d)/2)/48.02,float(t),int(changes),int(transitions)]
assert len(games)==48
for m in sorted({m for _,m in games}):
    print('matches',m,*[round(mean(games[s,m][0] for s in c),3) for c in [seeds[:3],seeds[3:],seeds]],'us',round(mean(games[s,m][1] for s in seeds),2))
prev={(int(s),int(g),m):list(map(int,r)) for s,g,m,n,*r in rows('sealed',Path('results/specialise'))}
for name in ['historical','fresh']:
    if name=='fresh' and not (root/'fresh.txt').exists():
        continue
    result={}
    for ss,gg,m,*r in rows(name):
        s,g=int(ss),int(gg)
        a,b,whole,limit,k,l,added,v,common,extra,continuous=map(int,r)
        assert a==k+l and k+added==v and max(a,b,whole,v)<=limit<=600
        assert common<=min(b,v) and continuous<=k and extra<=limit-whole
        if name=='historical':
            assert [a,b,whole,limit]==[prev[s,j,meth][4] for j,meth in [(100,'teacher'),(500,'teacher'),(500,'whole'),(500,'flexible')]]
            if m=='now':
                assert [v,k,l,added]==swap[s,'current']
        assert (s,g,m) not in result
        result[s,g,m]=list(map(int,r))
    assert len(result)==72
    for g,m in dict.fromkeys((g,m) for s,g,m in result):
        print(name,g,m,total(result[s,g,m] for s in seeds))
    for s in seeds:
        print(name,'per seed',s,result[s,500,'guard'])
print('Audit passed')

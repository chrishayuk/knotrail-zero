"""Reconstruct policy comparisons from deployment, proof and match ledgers."""
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
import sys

root = Path(sys.argv[1]) if len(sys.argv)>1 else Path('results/route')
primary = (101,102,103)
replica = (1,2,3)
seeds = primary + replica
def rows(key):
    with (root/f'{key}.txt').open() as f:
        next(f)
        for line in f:
            yield line.split()

methods = ['reference','early','sleep','fixed','legal','hash','cut','full','rand','sparse','tree']
def members(name):
    if name=='hash':
        return [f'hash{i}' for i in range(8)]
    if name=='cut':
        return [f'cut{k}' for k in range(4,41,4)]
    return [name]

sigs = Counter()
size = defaultdict(list)
for s in seeds:
    for ids,expected,actual in rows(f'groups-{s}'):
        sigs['groups']+=1
        sigs['terms']+=len(ids.split(','))
        sigs['same']+=expected==actual
        sigs['superset']+=set(expected.split(','))<=set(actual.split(','))
    for g,m,n,k,file_bytes,compiled,rule in rows(f'size-{s}'):
        if m!='original':
            f = root/f'players/{s}-{g}-{m}.zero'
            assert f.stat().st_size==int(file_bytes)
            text = f.read_text().splitlines()
            assert text[0]=='regions-v1 '+rule.replace(',',' ')
            masks=[int(l.split()[2]) for l in text if l.startswith('alt ')]
            assert len(masks)==int(k)
            if m in ('rand','sparse','tree'):
                assert all(sum(bool(v&bit) for v in masks)<=32 for bit in (1,2))
        if g=='500':
            size[m].append([int(n),int(k),int(file_bytes),int(compiled)])
print('Groups',sigs)
term=Counter((a,b,c,l) for _,_,_,a,b,c,l,_,_ in rows('term'))
print('Intervention on, off, context, left out',term)
assert sum(term.values())==59
assert sum(n for (a,b,_,_),n in term.items() if a!=b)==21

match={}
for s,m,k,w,d,l,cpu in rows('matches'):
    assert int(w)+int(d)+int(l)==4802
    match[int(s),m,int(k)]=((int(w)+.5*int(d))/48.02,float(cpu))
assert len(match)==342
streams=[1200013,1200014]
def points(seeds,name,j=0):
    return mean(match[s,m,k][j] for s in seeds for m in members(name) for k in streams)
for s in seeds:
    for k in streams:
        assert match[s,'original',k][0]==match[s,'full',k][0]
for m,v in size.items():
    print('cost',m,*(round(mean(x),2) for x in zip(*v)),round(points(seeds,m,1),3))
for cohort in (primary,replica):
    for name in methods:
        print('matches',cohort[0],name,round(points(cohort,name),3))
    print('per-seed',[(s,*(round(points([s],m),3) for m in ['sleep','full','fixed','tree'])) for s in cohort])
print('term match',[(m,round(points([101],m),3)) for m in ['joint','off','term']])
proof={}
for s,g,m,bits in rows('proof'):
    assert len(bits)==1800 and set(bits)<={'F','W'}
    proof[int(s),int(g),m]={i for i,b in enumerate(bits) if b=='W'}
assert len(proof)==273
def report(cohort,lo,hi):
    def wins(m,g=500):
        return {(s,i) for s in cohort for i in proof[s,g,m] if lo<=i<hi}
    a,b=wins('reference'),wins('early')
    print('open',cohort[0],lo,hi,'reference',len(a),'kept lost gained total neither')
    for name in methods:
        results=[]
        for m in members(name):
            v=wins(m)
            results.append((len(v&a),len(a-v),len(v-a),len(v),len(v-a-b)))
        print(name,*(round(mean(x),2) for x in zip(*results)))
    for m in ['tree','full','sparse']:
        panels=[wins(m,g) for g in [200,300,400,500]]
        print(m,'kept/total',[(len(a&v),len(v)) for v in panels],'all',len(a.intersection(*panels)))
    if cohort==primary and not lo:
        for s,i in sorted(wins('full')-a-b):
            print('novel',s,i,[m for m in ['fixed','legal','tree','sparse']+members('cut')+members('hash') if (s,i) in wins(m)])
    if cohort==primary:
        joint=proof[101,500,'joint'] & set(range(lo,hi))
        for m in ['off','term']:
            v=proof[101,500,m] & set(range(lo,hi))
            print('176',m,len(joint),len(joint-v),len(v-joint),len(v))
for c in (primary,replica):
    report(c,0,600)
    report(c,600,1800)

if (root/'sealed.txt').exists():
    data={}
    for s,m,n,a,k,l,g,w,u in rows('sealed'):
        n,a,k,l,g,w,u=map(int,(n,a,k,l,g,w,u))
        assert 0<n<=600 and k+l==a and k+g==w and u<=g
        data[int(s),m]=[n,a,k,l,g,w,u]
    assert len(data)==165
    for c in (primary,replica):
        for name in methods:
            values=[[sum(data[s,m][i] for s in c) for i in range(7)] for m in members(name)]
            print('sealed',c[0],name,*(round(mean(x),2) for x in zip(*values)))
        for s in c:
            print('sealed',s,'per-seed',[(m,data[s,m][1:]) for m in ['full','tree']])
    for m in ['joint','off','term']:
        print('sealed',m,data[101,m])
print('Audit passed')

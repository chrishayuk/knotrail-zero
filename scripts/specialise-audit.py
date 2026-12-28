"""Audit the frozen ledgers. This never generates positions or trains a player."""
from pathlib import Path
from statistics import mean
from collections import Counter
import sys

root=Path(sys.argv[1]) if len(sys.argv)>1 else Path("results/specialise")
cohorts=[(101,102,103),(1,2,3)]
seeds=sum(cohorts,())
dates=range(100,501,100)
def rows(name):
    with (root/(name+'.txt')).open() as f:
        next(f)
        for line in f:
            yield line.split()

profiles={(int(s),int(g)):list(map(int,x)) for s,g,*x in rows('profile')}
assert len(profiles)==600
oracle={}
for s,n,i,p,k,f,z,t in rows('oracle'):
    s,n,i,p,k=map(int,(s,n,i,p,k))
    f=int(f,16)
    assert z in ('W','F') and (not f or z=='W') and f<1<<n and 0<k<=min(n,7)
    oracle[s,n,i]=(f,z=='W',k)
assert len(oracle)==7200
for cohort in cohorts:
    for n in (2,100):
        count=Counter()
        for s in cohort:
            wins=[0]*n
            for i in range(600):
                f,z,k=oracle[s,n,i]
                for j in range(n):
                    wins[j]+=(f>>j)&1
                count['whole']+=bool(f)
                count['free']+=z
                count['root agreement extra']+=k==1 and z and not f
                count['alone']+=f.bit_count()==1
                count['extra']+=z and not f
            count['best']+=max(wins)
            if n==100:
                print(s,'best',max(wins),'at',5*(1+wins.index(max(wins))),'last',wins[-1])
        print(cohort[0],n,dict(count))
    for a,b in [(5,100),(105,400),(405,500)]:
        vals=[v for (s,g),v in profiles.items() if s in cohort and a<=g<=b]
        print(cohort[0],a,b,'opening middle late draw win',
              *[round(mean(100*r[j]/192 for r in vals),2) for j in range(3)],
              *[round(mean(100*r[j]/r[j+1] for r in vals),2) for j in (3,5)])
for n in [2,5,10,50,100]:
    table=[list(map(float,r)) for s in seeds for r in rows(f'scale-{s}') if int(r[0])==n]
    assert len(table)==6
    print('cost',*[round(mean(x),3) for x in zip(*table)])
for s in seeds:
    for arm in ['teacher','phase']:
        data=list(rows(f'{arm}-{s}-500'))
        assert len(data)==500 and all(int(r[0])==j for j,r in enumerate(data,1))
        selection=list(rows(f'selection-{arm}-{s}'))
        assert len(selection)==20 and all(int(r[2])==1024 and int(r[1])<=5 for r in selection)
        for g in dates:
            file=root/f'players/{arm}-{s}-{g}.zero'
            head=file.read_text().splitlines()[0]
            assert head.split()[1]==str(min(5,g//100+1))
            assert head.split(maxsplit=2)[2]==('phases' if arm=='phase' else selection[g//25-1][-1].replace(',',' '))
        # The 100-step selector can be replayed on the original columns.
        def columns(step):
            body=(root/f'players/{arm}-{s}-{step}.zero').read_text().split('\n',1)[1].split('prior ')
            latest=[t.split() for t in body[0].splitlines()]
            return [t[3:] for t in latest],[float(t[1]) for t in latest],[[float(w) for w in line.split()] for line in body[1:]]
        old,w,bank=columns(100)
        templates,_,final=columns(500)
        assert old==templates[:len(old)] and bank[0]==final[0] and w==final[1]
usage={(int(s),int(g)):list(map(int,n.split(','))) for s,g,n in rows('usage')}
assert len(usage)==30 and all(sum(n)==600 for n in usage.values())
print('profiles selected',[(s,usage[s,500]) for s in seeds])
scores={}
for s,g,m,k,w,d,l,cpu in rows('matches'):
    assert int(w)+int(d)+int(l)==4802 and k=='1500004'
    scores[int(s),int(g),m]=(int(w)+int(d)/2)/48.02
assert len(scores)==96
proof={}
for s,g,m,bits in rows('proof'):
    assert len(bits)==600 and set(bits)<={'W','F'}
    proof[int(s),int(g),m]={i for i,b in enumerate(bits) if b=='W'}
assert len(proof)==240
for s,g,i,f,z in rows('ceiling'):
    key=int(s),int(g)
    f=int(f,16)
    assert not f or int(z)
    assert bool(f&1)==(int(i) in proof[*key,'first'])
    assert bool(f&(1<<(len(usage[key])-1)))==(int(i) in proof[*key,'latest'])
    for m,v in [('whole',f),('flexible',int(z))]:
        w=proof.setdefault((*key,m),set())
        if v:w.add(int(i))
assert len(proof)==300
methods=['teacher','latest','first','equal','mid','random','phase','sleep','whole','flexible']
for c in cohorts:
    for m in methods:
        def wins(g):
            return {(s,i) for s in c for i in proof[s,g,m]}
        v=[wins(g) for g in dates]
        a,b=v[0],v[-1]
        print('open',c[0],m,[len(x) for x in v],len(a&b),len(a-b),len(b-a),len(set.intersection(*v)),
            *[round(mean(scores[s,g,m] for s in c),3) for g in (100,500) if m not in methods[-2:]])
if (root/'sealed.txt').exists():
    result={}
    for s,g,m,n,*values in rows('sealed'):
        a,k,l,b,w,t,h,u=map(int,values)
        assert int(n)==600 and a==k+l and w==k+b and t<=k and u<=w
        result[int(s),int(g),m]=list(map(int,values))
    assert len(result)==300
    for s in seeds:
        for g in dates:
            a=result[s,g,'teacher']
            assert a[4]<=result[s,g,'flexible'][4] and a[7]<=result[s,g,'flexible'][7]
            for m in methods:
                r=result[s,g,m]
                assert r[0]==result[s,100,m][4] and r[6]<=result[s,100,'sleep'][4]
                if g>100: assert r[5]<=result[s,g-100,m][5]
        print('sealed seed',s,result[s,500,'teacher'],*[round(scores[s,g,'teacher'],3) for g in [100,500]])
    for c in cohorts:
        for m in methods:
            totals=[sum(result[s,g,m][4] for s in c) for g in dates]
            print('sealed',c[0],m,totals,[sum(x) for x in zip(*(result[s,500,m] for s in c))])
print('All checks passed')

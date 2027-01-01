"""Zero moves first, without search, and every reply is tried. Where does it give the win away?
python3 work/perfect/climb.py MIND OUT CAP EXACT
A level is one move of Zero. Every board is checked up to move EXACT. After that up to CAP boards of a level, and those counts are estimates.
OUT gets a line for every board checked: the moves from 0, Zero's column, and the solver's score of each column."""
import json,random,subprocess,sys,time
from concurrent.futures import ThreadPoolExecutor
mind,out=sys.argv[1:3];CAP=int(sys.argv[3]);EXACT=int(sys.argv[4])
LINES=[[7*(y+k*b)+x+k*a for k in range(4)] for y in range(6) for x in range(7) for a,b in((1,0),(0,1),(1,1),(1,-1)) if 0<=x+3*a<7 and 0<=y+3*b<6]
AT=[[l for l in LINES if c in l] for c in range(42)]
def board(moves):
    cells=[0]*42;h=[0]*7;won=False
    for i,c in enumerate(moves):
        c=int(c);at=7*h[c]+c;cells[at]=1+i%2;h[c]+=1
        won=any(all(cells[x]==cells[at] for x in l) for l in AT[at])
    return tuple(cells),h,won
mirror=lambda m:''.join(str(6-int(c)) for c in m)
RES={board(m)[0] for l in open('work/arena/kept.txt') for m in(l.strip(),mirror(l.strip()))}
def zero(all_):
    o=subprocess.run(['target/release/examples/zero','play','connect-four',mind],input=''.join(f'0 {m}\n' for m in all_),capture_output=True,text=True).stdout.split('\n')
    return [int(l.split()[0]) for l in o[:len(all_)]]
def solve(all_):
    def part(p):
        o=subprocess.run(['work/crossover/pons','-a','-b','work/crossover/7x6.book'],input=''.join(''.join(str(int(c)+1) for c in m)+'\n' for m in p),capture_output=True,text=True).stdout.splitlines()
        return [[int(x) for x in l.split()[-7:]] for l in o]
    n=max(1,len(all_)//10+1)
    with ThreadPoolExecutor(10) as ex: return [r for p in ex.map(part,[all_[i:i+n] for i in range(0,len(all_),n)]) for r in p]
rng=random.Random(7);front=[''];seen=set();mass={'':1.0};lost=0.0;f=open(out,'w');t=time.time();held=0;alive=1.0;exact=True
print('move  boards  checked  kept the win  to a draw  to a loss  won here')
wrong=boards=0
for level in range(1,22):
    if not front: break
    n=len(front)
    if level>EXACT and n>CAP: front=rng.sample(front,CAP);exact=False
    plays,scores=zero(front),solve(front);nxt=[];kept=draw=loss=won=0;here={}
    for m,c,s in zip(front,plays,scores):
        f.write(f'{m} {c} {" ".join(map(str,s))}\n')
        w=mass.get(m,0.0)
        if s[c]<=0:
            draw+=s[c]==0;loss+=s[c]<0
            if level<=EXACT: lost+=w
            continue
        kept+=1;now=m+str(c);cells,h,over=board(now)
        if over: won+=1;continue
        free=[r for r in range(7) if h[r]<6]
        for r in free:
            k=board(now+str(r))[0]
            if k in RES: held+=1;continue
            if k not in seen: seen.add(k);nxt.append(now+str(r));here[k]=now+str(r)
            if k in here: mass[here[k]]=mass.get(here[k],0.0)+w/len(free)
    alive*=kept/len(front)
    if level<=EXACT: wrong+=draw+loss;boards+=len(front)
    print(f'{level:4} {n:7} {len(front):8} {kept:8} {100*kept/len(front):5.1f}% {draw:9} {loss:9} {won:9}   {"exact" if exact else "sampled"}  {time.time()-t:.0f} s',flush=True)
    front=nxt
print(f'LOST {100*lost:.4f} percent: how often a defender who picks replies at random is given the win back, through move {EXACT}.')
print(f'WRONG {wrong} of {boards} boards through move {EXACT}. Reserved boards left out: {held}.')

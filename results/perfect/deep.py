"""Whole games, Zero first and without search. Does it keep the win to the end?
python3 work/perfect/deep.py MIND GAMES [SEED OUT]
Two defenders. One replies at random. The other makes two random replies, and then always the reply that loses slowest.
With OUT, one defender for lessons: one to four random replies, then the slowest loss, but one reply in four at random.
OUT gets every board of Zero: the moves, its column, and the solver's score of each column."""
import collections,random,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
mind,N=sys.argv[1],int(sys.argv[2]);SEED=int(sys.argv[3]) if len(sys.argv)>3 else 11;OUT=open(sys.argv[4],'w') if len(sys.argv)>4 else None
def zero(all_):
    o=subprocess.run(['target/release/examples/zero','play','connect-four',mind],input=''.join(f'0 {m}\n' for m in all_),capture_output=True,text=True).stdout.split('\n')
    return [int(l.split()[0]) for l in o[:len(all_)]]
def solve(all_):
    def part(p):
        o=subprocess.run(['work/crossover/pons','-a','-b','work/crossover/7x6.book'],input=''.join(''.join(str(int(c)+1) for c in m)+'\n' for m in p),capture_output=True,text=True).stdout.splitlines()
        return [[int(x) for x in l.split()[-7:]] for l in o]
    n=max(1,len(all_)//10+1)
    with ThreadPoolExecutor(10) as ex: return [r for p in ex.map(part,[all_[i:i+n] for i in range(0,len(all_),n)]) for r in p]
mirror=lambda m:''.join(str(6-int(c)) for c in m)
RES={frozenset((m[i::2],i) for i in(0,1)) for l in open('work/arena/kept.txt') for m in(l.strip(),mirror(l.strip()))}  # a coarse key is enough: the same stones in each column order
for who in(('lessons',) if OUT else ('random','stubborn')):
    rng=random.Random(SEED);live=['']*N;free_first=[1+i%4 for i in range(N)];kind=dict(zip(range(N),free_first))
    live=[(i,'') for i in range(N)];first=collections.Counter();won=0;done=0
    for move in range(1,22):
        if not live: break
        ms=[m for _,m in live];plays,scores=zero(ms),solve(ms);nxt=[]
        for (i,m),c,s in zip(live,plays,scores):
            if OUT: OUT.write(f'{m} {c} {" ".join(map(str,s))}\n')
            if s[c]<=0: first[move]+=1;continue
            if s[c]==22-len(m)//2-1 and s[c]>0 and s[c]==max(s) and 22-s[c]-len(m)//2==1: won+=1;continue
            nxt.append((i,m+str(c)))
        if not nxt: break
        replies=solve([m for _,m in nxt]);live=[]
        for (i,m),s in zip(nxt,replies):
            free=[r for r in range(7) if s[r]>-1000]
            if not free: won+=1;continue
            slow=who=='stubborn' and len(m)>=5 or who=='lessons' and len(m)>=2*kind[i]+1 and rng.random()>=0.25
            if slow: best=max(s[r] for r in free);free=[r for r in free if s[r]==best]
            live.append((i,m+str(rng.choice(free))))
    gave=sum(first.values())
    print(f'{mind} against the {who} defender: gave the win away in {gave} of {N} games ({100*gave/N:.2f}%). By move: '+' '.join(f'{k}:{v}' for k,v in sorted(first.items())))

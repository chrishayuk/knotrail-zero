import atexit, json, random, sys
from functools import lru_cache
from pathlib import Path
from events import ask, roles, run, seed

sys.path.insert(0, "search-study/othello-replay")
from panel import start, options, apply
sys.path.insert(0, "search-study/twin")
import rivals
rivals.lab=Path("work/cup/rivals")


def replay(moves):
    b=start()
    for j,m in enumerate(moves):
        apply(b,"BW"[j%2],m)
    return b


def bits(b,c):
    return sum(1<<i for i,x in enumerate(b) if x==c)


def canonical(b):
    xs=[]
    for _ in range(4):
        xs.extend(("".join(b),"".join(b[::-1][i^7] for i in range(64))))
        b=[b[(i%8)*8+7-i//8] for i in range(64)]
    return min(xs)


def panel():
    seen=set()
    for data in json.loads(Path("foundation/results/games.json").read_text()).values():
        for j,path in enumerate(data["games"][::2]):
            seen.add(canonical(replay(bytes.fromhex(path)[:8+8*(j%2)])))
    for path in Path("search-study/twin/results/ot-starts.txt").read_text().splitlines():
        seen.add(canonical(replay(bytes.fromhex(path))))
    rng=random.Random(4631002)
    roots=[]
    while len(roots)<512:
        b=start()
        path=[]
        for j in range(8+8*(len(roots)%2)):
            turn="BW"[j%2]
            legal=options(b,turn)
            if not legal:
                break
            path.append(rng.choice(legal))
            apply(b,turn,path[-1])
        else:
            key=canonical(b)
            if key not in seen and options(b,"B"):
                seen.add(key)
                roots.append(bytes(path).hex())
    return roots


@lru_cache(None)
def engine(level):
    ed=rivals.Edax(level)
    atexit.register(ed.close)
    return ed


def native(b,ply,role,i,n,us,check=False):
    a,c="BW"[ply%2],"WB"[ply%2]
    query=f"{bits(b,a)} {bits(b,c)} {role} {seed('o',i,ply)} {ply} {n}"
    m,k,t=ask(["work/cup/o/meter"],query+" "+str(us)).split()
    if check:
        assert [m,k]==ask(["work/othello/zero-othello"],query).split()
    assert us or int(k)==(n if role in ("uct","guided","champion") else 0)
    return int(m),int(k),round(float(t),2)


def external(b,path,legal,role):
    if role=="azg":
        board={i:1 if c=="B" else -1 for i,c in enumerate(b) if c!="."}
        return rivals.neural([(board,(-1)**len(path),legal)])[0],0,None
    return engine(int(role[-1])).choose(path),None,None


def game(i,root,a,b,n,us,seat):
    path=list(bytes.fromhex(root))
    board=replay(path)
    credit=[0.,0.]
    log=[]
    while True:
        side=len(path)%2
        role=a if side==seat else b
        turn="BW"[side]
        legal=options(board,turn)
        if not legal:
            if not options(board,"WB"[side]):
                break
            move,k,cpu=64,0,0
        else:
            credit[side]+=us
            if role.startswith("edax") or role=="azg":
                move,k,cpu=external(board,path,legal,role)
            else:
                sims=n if role=="uct" and n else 100
                move,k,cpu=native(board,len(path),role,i,sims,max(1,round(credit[side])) if us else 0)
            assert move in legal,(role,move,legal,path)
            credit[side]-=cpu or 0
        log.append([k,cpu])
        path.append(move)
        apply(board,turn,move)
    diff=board.count("B")-board.count("W")
    return [bytes(path).hex(),((diff>0)-(diff<0))*(-1)**seat,log]


if __name__=="__main__":
    roots=panel()
    for i,path in enumerate(roots[:32]):
        b=replay(bytes.fromhex(path))
        for role in (*roles,"uct"):
            native(b,len(path)//2,role,i,100,0,True)
    for role in ("azg","edax1","edax3"):
        assert external(b,bytes.fromhex(path),options(b,"B"),role)[0] in options(b,"B")
    print("128 fixed-budget matches to reference and 3 rival checks passed",flush=True)
    run("o",roots,game)

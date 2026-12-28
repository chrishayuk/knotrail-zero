"""Summarise every probe and keep a compressed map of training decisions."""
from collections import Counter, defaultdict
from hashlib import file_digest
from pathlib import Path
from sys import argv
import lzma

if not __debug__:
    raise RuntimeError("assertions required")
out, work = map(Path, argv[1:])
old = Path("results/behaviour")
summary = ["history changes affected_visits affected_states affected_roots gained_roots lost_roots later_single same_board_conflicts strict_owner_split"]
checks = []
for s in [101,102,103,1,2,3]:
    def lines(key):
        p = work / f"{key}-{s}.txt"
        with p.open("rb") as f:
            checks.append(f"{file_digest(f,'sha256').hexdigest()}  {p.name}")
        with p.open() as f:
            next(f)
            for line in f:
                yield line.split()
    old_trials = [[int(i) for i in line.split()[3:]] for line in (old/f"trials-{s}.txt").read_text().splitlines()
                  if line.startswith("archive ")]
    maps = [list(map(int,line.split())) for line in (out/f"map-{s}.txt").read_text().splitlines()[1:]]
    assert len(maps) == len(old_trials)
    nodes = set()
    changes = {}
    roots, gained, lost = set(),set(),set()
    changed = Counter()
    visits = 0
    for row in lines("effects"):
        t,r,a,b=map(int,row[:4])
        assert row[4:]
        visits+=len(row)-4
        nodes.update(int(v.split(".")[0]) for v in row[4:])
        changed[t]+=1
        roots.add(r)
        if a!=b:
            changes[t,r]=b
            (gained if b else lost).add(r)
    # The original state index also includes unaffected proof states.
    # Retain only nodes referenced by effects. Full indexes are rebuildable.
    selected = {}
    for i,mine,theirs,owner,key in lines("nodes"):
        if int(i) in nodes:
            selected[int(i)]=(int(mine),int(theirs),int(owner),int(key))
    assert nodes==selected.keys()
    counts=defaultdict(Counter)
    later_single=0
    signs=defaultdict(lambda:[set(),set()])
    strict=defaultdict(lambda:[set(),set()])
    for row in lines("probes"):
        t,r,g,depth,i,k,a,b,br,rev=map(int,row)
        assert a!=b and k==selected[i][-1] and changes.pop((t,r))==g
        c=counts[t]
        signs[t,k][g].add(i)
        if br:
            strict[t,k][g].add(i)
        c[4 if g else 5]+=1
        if not g:
            c[10 if depth==1 else 11]+=1
            c[12]+=a//6==b//6
            c[13 if br else 14]+=1
            c[15]+=rev
            later_single+=depth>1 and br
    assert not changes
    same=owner=0
    for (t,k),(neg,pos) in signs.items():
        if neg and pos:
            counts[t][7]+=1
            counts[t][9]+=len(neg&pos)
            same+=bool({selected[i][:2] for i in neg}&{selected[i][:2] for i in pos})
    for (t,k),(neg,pos) in strict.items():
        if neg and pos:
            counts[t][8]+=1
            owner+=bool({selected[i][2] for i in neg}.isdisjoint({selected[i][2] for i in pos}))
    for t,(m,prev) in enumerate(zip(maps,old_trials,strict=True),1):
        assert m[0]==t and [m[j] for j in (1,2,4,5,6)]==prev
        assert m[3]==changed[t]
        assert all(counts[t][j]==m[j] for j in [4,5,*range(7,16)])
    summary.append(f"{s} {sum(changed.values())} {visits} {len(nodes)} {len(roots)} {len(gained)} {len(lost)} {later_single} {same} {owner}")
    with lzma.open(out/f"trace-{s}.txt.xz","wt",preset=3) as sink:
        sink.write("node mine theirs owner address\n")
        for i,n in selected.items():
            sink.write(f"{i} {' '.join(map(str,n))}\n")
        for key in ["effects","probes"]:
            with (work/f"{key}-{s}.txt").open() as f:
                for line in f:
                    sink.write(line)
    print(summary[-1],flush=True)
(out/"trace-summary.txt").write_text("\n".join(summary)+"\n")
(out/"scratch.sha256").write_text("\n".join(checks)+"\n")

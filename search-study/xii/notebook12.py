"""Small offline challenge using only standard-library Python."""

import json
from pathlib import Path
from textwrap import dedent

cells = []


def cell(text, md=False):
    r = dict(
        cell_type="markdown" if md else "code",
        id="authority-" + str(len(cells)),
        source=dedent(text).strip().splitlines(True),
        metadata={},
    )
    if not md:
        r.update(execution_count=None, outputs=[])
    cells.append(r)


cell(
    """
# Can a single authority setting keep both wins?
Run from this directory or the repository root with Python 3.12. The first example uses the archived Othello score vectors for two six-empty positions. The other experiments read newly generated data. All measurements concern fixed players. A winning first move and a won strategy are separate measurements.
""",
    True,
)
cell(
    """
import gzip,json
from pathlib import Path
from fractions import Fraction as Q
from statistics import mean,stdev
D=Path('search-study/xii/results')
if not D.exists(): D=Path('results')
def load(file):
    f=D/file
    return json.loads(gzip.decompress(f.read_bytes()) if f.suffix=='.gz' else f.read_bytes())
first,late,second=load('witness.json')
def decision(row,weight):
    def score(a):
        m,x,y,_=a
        return round(x*1e6)+weight*(round(y*1e6)-round(x*1e6))
    m=max(row['values'],key=score)[0]
    return 'ABCDEFGH'[m%8]+str(1+m//8),row['truth'][str(m)]
for fraction in [0,Q(1,2),1]:
    print(fraction,decision(first,fraction),decision(second,fraction))
print('Separate choices',decision(first,1),decision(second,0))
assert all(z==1 for z in late['truth'].values())
"""
)
cell(
    """
## Exact intervals
Inspect the upper envelope of all candidate scores. Each record gives move ID, lower and upper proportional weight, and two inclusion flags for ties. Endpoint choice with the lower move ID wins a tie. The computed intervals concern only the disputed term in these frozen scores.
""",
    True,
)
cell(
    """
def winners(row):
    return [(Q(a),Q(b)) for m,a,b,l,r in row['ranges'] if row['truth'][str(m)]==1]
a,b=winners(first),winners(second)
print(a,b)
assert min(x for x,y in a)>max(y for x,y in b)
for game in ['o','c']:
    f=load(game+'-ceiling.gz')
    top=max(n for _,n in f['curve'])
    local=sum(v['best']==v['ceiling'] for v in f['details'])
    print(game,'best fixed vs hindsight state-specific',top,local,'of',len(f['details']))
"""
)
cell(
    """
## Recompute replication from the paired games and individual root IDs
Change the game or remove the replication prefix to inspect the first panel. Each start supplies a pair of games with colours exchanged. Strict requires a gain, no losses and lower 95% score bound above 50%. Change the budget to 0, 0.001, 0.005 or 0.01. The 0.005 threshold was registered before playing.
""",
    True,
)
cell(
    """
game='o'
replication=True
budget=0.005
def examine(game,replication,budget):
    path='replication/'+game+'-exam.gz' if replication else game+'-11-exam.gz'
    data=load(path)
    def wins(k):return {i for i,r in enumerate(data['roots']) if r[k+1][2]}
    start=wins(0)
    for k,name in enumerate(data['names'][:9]):
        w=wins(k)
        points=[25*r[k] for r in data['games']]
        t=1.961124 if replication else 1.962284
        lb=mean(points)-t*stdev(points)/len(points)**0.5
        passes=len(w)>len(start) and len(start-w)<=budget*len(start) and lb>50
        print(name,len(w-start),len(start-w),round(mean(points),2),passes)
examine(game,replication,budget)
examine('c',True,budget)
"""
)
cell(
    """
## Inspect a learned authority decision
Look at a position where the two endpoints differed. These training labels came from paired continuations. Exact values are independent assessment. The examples deliberately oversample disagreements. Pick a different row or tree to inspect a failure.
""",
    True,
)
cell(
    """
index=0
raw=load(game+'-challenge.gz')[index]
truth=load(game+'-11-exam.gz')['challenge'][index]
votes=[]
for history in load(game+'-trees.json'):
    node=history['consequence']
    while 'col' in node:
        x=raw[-2][node['col']]
        print('feature',node['col'],'value',x,'threshold',node['threshold'])
        node=node['left' if x<=node['threshold'] else 'right']
    votes.append(int(node['value']>0))
choice=int(sum(votes)>=2)
print('votes',votes,'off / on / chosen',truth[1],truth[2],truth[9])
assert truth[9][0]==truth[1+choice][0]
"""
)
if __name__ == "__main__":
    ns = {}
    for c in cells:
        if c["cell_type"] == "code":
            exec("".join(c["source"]), ns)
    doc = dict(
        nbformat=4,
        nbformat_minor=5,
        metadata=dict(
            kernelspec=dict(name="python3", display_name="Python 3", language="python")
        ),
        cells=cells,
    )
    Path(__file__).with_name("Authority.ipynb").write_text(
        json.dumps(doc, indent=1) + "\n"
    )

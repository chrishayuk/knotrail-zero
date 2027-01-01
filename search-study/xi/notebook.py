"""Execute and export an offline Python notebook, using the recorded results only."""

import json
from pathlib import Path
from textwrap import dedent

cells = []


def add(text, md=False):
    r = dict(
        id=f"xi-{len(cells)}",
        cell_type="markdown" if md else "code",
        source=dedent(text).strip().splitlines(True),
        metadata={},
    )
    if not md:
        r.update(outputs=[], execution_count=None)
    cells.append(r)


add(
    """
# Which updates should stay?
Run with Python 3.12 from the repository root or here. These are fixed Othello policy outcomes on six-empty roots against every legal reply. The opponent can adapt to that policy. A lost guarantee can be a draw or a defeat. Paired games are a separate measurement. Inspect recorded outcomes here, or use the native replay instructions to recompute them.
""",
    True,
)
add(
    """
from pathlib import Path
from statistics import mean,stdev
import json,gzip
base=Path('search-study/xi/results')
if not base.exists():base=Path('results')
def load(name):
    f=base/name
    return json.loads(gzip.decompress(f.read_bytes()) if f.suffix=='.gz' else f.read_bytes())
def wins(s):return int.from_bytes(bytes.fromhex(s),'little')
def change(x,y):return (y&~x).bit_count(),(x&~y).bit_count()
def score(p):return 25*mean(map(int,p))
def ci(x):
    half=(2.20098516 if len(x)==12 else 1.96228)*stdev(x)/len(x)**.5
    return tuple(round(v,3) for v in (mean(x),mean(x)-half,mean(x)+half))
R=[r for h in range(12) for r in load(f'lattice-{h}.gz')]
F=[r for h in range(12) for r in load(f'fresh-{h}.gz')]
def effect(r,m):return (*change(wins(r['wins'][0]),wins(r['wins'][m])),score(r['pairs'][m]))
assert len(R)==len(F)==120
print('Distinct coordinates per offer',mean(len(set(tuple(t[1:4]) for t in r['block'])) for r in R))
"""
)
add(
    """
## Replay the locked choice
The zero-loss hindsight maximum uses gains, paired points, smaller slot count and smaller mask, in that order. An unchanged player cannot count as a gain. The t intervals describe variation between history averages conditional on the shared panel and upstream players.
""",
    True,
)
add(
    """
for i,label in enumerate(('frozen','refit')):
    totals=[0,0,0,0]
    rates=[]
    for r,f in zip(R,F):
        offset=256*i
        values=[effect(r,m+offset) for m in range(256)]
        options=[m for m,(g,l,s) in enumerate(values) if g>0 and not l]
        best=max(options,key=lambda m:(values[m][0],values[m][2],-m.bit_count(),-m),default=0)
        assert best==load_picks[r['h']*10+r['j']][label]['maximum']
        g,l,s=effect(f,f['names'].index(label+'-maximum'))
        flags=[255 in options,bool(best),bool(g and not l),bool(g and not l and s>50)]
        totals=[x+y for x,y in zip(totals,flags)]
        rates.append(100*int(flags[2]))
    print(label,'whole / any / replicated / replicated and above 50%',totals)
    print('Retest % across 120',ci([mean(rates[h:h+10]) for h in range(0,120,10)]))
""".replace(
        "for i,label", 'load_picks=load("picks.json")\nfor i,label'
    )
)
add(
    """
## Intervene
Change h, lesson or mask. Bit 0 is the earliest update. Masks 1, 2 and 16 in this example each operate on one coordinate. Full mask 255 restores the original revision. Fitted deletion and refitting describe different counterfactuals.
""",
    True,
)
add(
    """
h,lesson,mask=11,8,1
r=R[h*10+lesson-1]
print('slot inputs and fitted coefficients',[(v[1],v[2],v[-1]) for v in r['block']])
for m in dict.fromkeys([0,mask,255-mask,255]):
    print(m,'keep fitted',effect(r,m),'refit',effect(r,256+m))
print('Outcomes are (added, lost, direct score %)')
"""
)
add(
    """
## A selected address on the fourth panel
Read the policy outcomes independently of the summary. Compare the score from the same paired starts. No second choice is made here. This panel estimates an effect for one selected learner.
""",
    True,
)
add(
    """
p=load('address/proof-11.gz')
games=load('address/play.gz')['scores']
def ids(m):
    i=p['names'].index(m)*2+1
    return {j for j,(_,row) in enumerate(p['rows']) if row[i]==1}
start=ids('entry')
for m in ('entry','1','2','19','236','255'):
    print(m,len(ids(m)-start),len(start-ids(m)),ci([25*s for s in games[m]]))
assert len(ids('1')-start)==16 and len(start-ids('1'))==2
print('Full minus one coordinate, paired difference in pp',ci([25*(a-b) for a,b in zip(games['255'],games['19'])]))
"""
)
add(
    """
## An acquisition and a regression
Check the penalty on every move in the witness. Use weight zero to undo the intervention. Exact outcomes refer only to the recorded policies. Computing a new guarantee for an arbitrary weight would require replaying every defence.
""",
    True,
)
add(
    """
for w in load('address/witness.json'):
    if w['index'] not in (257,6805):continue
    print(w['index'],w['side'],'to play')
    for i in range(0,64,8):print(w['board'][i:i+8])
    assert all(new==old-9488*n for move,n,old,new in w['values'])
    for i,weight in enumerate([0,-9488,0]):
        choice=max(w['values'],key=lambda r:r[2]+weight*r[1])[0]
        assert choice==w['paths'][i%2][0]
        print(weight,choice,'worst outcome',w['after' if weight else 'before'])
"""
)
add(
    """
## Ten chances to improve
Count only strict new guarantees without an immediate loss. How many total original guarantees did the final learner lose? The branches use separate trajectories and a separate endgame panel.
""",
    True,
)
add(
    """
trajectory=load('autonomous/trajectory.json')
for a in ('whole','single','combine'):
    steps=[step for history in trajectory for step in history[a]]
    print(a,'taken',sum(s['take'] for s in steps),'lossless',sum(s['run']>0 for s in steps),'longest',max(s['run'] for s in steps),'missing',sum(h[a][-1]['missing'] for h in trajectory),'score',ci([h[a][-1]['strength'] for h in trajectory]))
"""
)
if __name__ == "__main__":
    context = {}
    for c in cells:
        if c["cell_type"] == "code":
            exec("".join(c["source"]), context)
    doc = dict(
        cells=cells,
        nbformat=4,
        nbformat_minor=5,
        metadata=dict(
            kernelspec=dict(name="python3", display_name="Python 3", language="python")
        ),
    )
    Path(__file__).with_name("Interference.ipynb").write_text(
        json.dumps(doc, indent=1, ensure_ascii=False) + "\n"
    )

"""Build and execute the standard-library notebook from the locked records."""

from pathlib import Path
import json
from textwrap import dedent

cells = []


def add(text, md=False):
    c = dict(
        cell_type="markdown" if md else "code",
        metadata={},
        source=dedent(text).strip().splitlines(True),
        id=f"ix-{len(cells)}",
    )
    if not md:
        c.update(execution_count=None, outputs=[])
    cells.append(c)


add(
    """
# Who chooses what Zero learns next?

A portable intervention on recorded Othello branches. Run from this folder or the repository root with Python 3.12. No model fitting or server is required.

Change the history, lesson or opening index. Examine the first decision. At the same starting position the teacher's ordered search counts are identical. The policy that played the move determined the next question.
""",
    True,
)
add(
    """
import gzip, hashlib, json, statistics as st
from pathlib import Path
root=next(d for d in (Path('results'),Path('search-study/ix/results')) if (d/'coverage.json').exists())
def load(name):
    f=root/name
    return json.loads(gzip.decompress(f.read_bytes()) if name.endswith('.gz') else f.read_bytes())
for prefix in ('','private/','repeat-selection/'):
    for f,digest in load(prefix+'lock.json').items():
        assert hashlib.sha256((root/prefix/f).read_bytes()).hexdigest()==digest
h,j,g=0,0,0
def square(m):
    return chr(65+m%8)+str(1+m//8)
def display(game):
    m,a,b,*counts=game[0]
    for i in range(0,64,8):
        print(' '.join('+' if k==m else 'B' if a>>k&1 else 'W' if b>>k&1 else '.' for k in range(i,i+8)))
    print('Black places at',square(m), '· next state',game[1][1:3])
a,b=[load(f'{m}-{h}.gz')[j]['records'][g] for m in ('self','random')]
assert a[0][1:]==b[0][1:]
display(a)
display(b)
print('Recorded UCT 64 visits',dict(zip(map(square,a[0][3::2]),a[0][4::2])))
"""
)
add(
    """
## Reconstruct the primary comparison

Edit the intervention below. Each alternative is a complete frozen history. Count a win only when the learner's entire strategy survives every legal response on that root. Identity follows the root within a history, including after a loss and recovery.
""",
    True,
)
add(
    """
arm='learned' # try 'challenge', 'novelty', 'self', 'mix', 'random', 'replay' or 'dispute'
proofs=[load(f'proof-{k}.gz') for k in range(12)]
def wins(p,key):
    idx=p['names'].index(key)
    return {i for i,(_,z) in enumerate(p['rows']) if z[2*idx+1]==1}
def interval(values):
    assert len(values)==12
    center=st.mean(values)
    half=2.20098516*st.stdev(values)/12**.5
    return [round(x,3) for x in (center,center-half,center+half)]
gains=[]
for k,p in enumerate(proofs):
    last=seen=start=wins(p,'entry')
    for t in range(1,11):
        now=wins(p,arm+str(t))
        if h==k: print(t,'first gains',sorted(now-seen),'recovered',sorted((now&seen)-last),'lost',sorted(last-now))
        last,seen=now,seen|now
    gains.append(len(last)-len(wins(p,'uniform10')))
print('Paired wins vs uniform path selection',gains,interval(gains))
assert interval(gains)==[round(x,3) for x in load('summary.json')['contrasts'][arm]['uniform']['wins']]
"""
)
add(
    """
## Inspect a disputed guarantee

The two sequences show the worst legal continuation found by the separate array-board audit. A single losing path refutes a guarantee. A single winning path cannot prove one. Run defences.py to enumerate all replies.
""",
    True,
)
add(
    """
audit=load('defences.gz')
print('Terminal paths',sum(d['leaves'] for d in audit))
for k,d in enumerate(audit):
    if not d['roots']:continue
    i=next(iter(d['roots']))
    print('History',k,'root',i)
    for label,(v,path) in zip(('uniform10','learned10'),d['roots'][i]):
        a,z=proofs[k]['rows'][int(i)]
        idx=2*proofs[k]['names'].index(label)
        assert [path[0],v]==z[idx:idx+2]
        print(label,v,[square(m) if m!=64 else 'pass' for m in path])
    break
"""
)
add(
    """
## Choose a curriculum by its consequences

Use the private games to choose among nine branches and carry that choice into a new tournament. Compare against a uniformly drawn branch and the unchanged entry. The second tournament uses new openings and the same learners. Change the selection key to 'private' to use imitation gain or 'veto' to allow abstention.
""",
    True,
)
add(
    """
criterion='pick'
records=load('repeat-selection/selection.json')
test=load('repeat-test/summary.json')['scores']
def points(scores,method):
    return scores[method]
vs_random=[]
vs_entry=[]
for i,(r,s) in enumerate(zip(records,test)):
    choice=r[criterion]
    if criterion=='pick':assert r['scores'][choice]==max(v for m,v in r['scores'].items() if m!='entry')
    x=points(s,choice)
    vs_random.append(x-st.mean(v for m,v in s.items() if m!='entry'))
    vs_entry.append(x-s['entry'])
    print(i,choice,'private',r['scores'][choice],'fresh',x)
print('Paired points against random branch',interval(vs_random))
print('Paired points against entry',interval(vs_entry))
"""
)
add(
    """
The unit is a learning history. The twelve histories share three bases, two selector fits and a fixed opponent. Intervals are conditional. A successful branch selector would still have paid for nine trajectories and a private tournament. Testing future learning on new lineages is a separate experiment. See reproduce.md for native replay and the independent rules checks.
""",
    True,
)

if __name__ == "__main__":
    ns = {}
    for c in cells:
        if c["cell_type"] == "code":
            exec("".join(c["source"]), ns)
    doc = dict(
        nbformat=4,
        nbformat_minor=5,
        cells=cells,
        metadata=dict(
            kernelspec=dict(name="python3", display_name="Python 3", language="python")
        ),
    )
    Path(__file__).with_name("Experience.ipynb").write_text(
        json.dumps(doc, indent=1, ensure_ascii=False) + "\n"
    )

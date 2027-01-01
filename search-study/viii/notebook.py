"""Build the offline notebook from archived data and the independent rules checker."""

import json
from pathlib import Path
from textwrap import dedent

root = Path(__file__).resolve().parent
cells = []


def add(s, markdown=False):
    d = dict(
        cell_type="markdown" if markdown else "code",
        id=f"step-{len(cells)}",
        metadata={},
        source=dedent(s).strip().splitlines(True),
    )
    if not markdown:
        d.update(outputs=[], execution_count=None)
    cells.append(d)


add(
    """
# Does undo restore the learner?

Use Python 3 and the recorded evidence in this checkout. No Jupyter extensions, server, solver or training runs are required. This notebook checks file identity and replays an intervention from raw native move scores. The separate restore.py command reopens the actual Knotrail objects.

## 1 · Two histories, one first move

The first checkpoint includes a particular conditional assignment. In the second, its pair is available with no condition. Both choose G2. After White replies F8, what would each play?
""",
    True,
)
add("""
import gzip
import json
import hashlib
import statistics as st
from pathlib import Path
here=next(p for p in (Path('.'),Path('search-study/viii')) if (p/'results/restoration.json').exists())
def load(name):
    p=here/'results'/name
    return json.loads(gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes())
events=load('restoration.json')
for event in events:
    print(event['event'], event['tip'][:16], event['digest'][:16])
for i,file in [(0,'original'),(1,'without')]:
    db=gzip.decompress((here/'results'/(file+'.knotrail.gz')).read_bytes())
    assert hashlib.sha256(db).hexdigest()==events[i]['input']
for field in ['digest','tip']:
    a,b,c,d=[e[field] for e in events]
    assert a==c==d and a!=b
example=load('../../vii/transfer/results/cuts/joint.gz')
""")
earlier = json.loads((root.parent / "vii/transfer/Inheritance.ipynb").read_text())
add(
    next(
        "".join(c["source"])
        for c in earlier["cells"]
        if "def verify(case)" in "".join(c["source"])
    )
)
add("""
# Select intact, release, mute, refit, reattach, restore or replay
action='restore'
variant={'intact':0,'release':1,'mute':2,'refit':3,'reattach':4,'restore':0,'replay':0}[action]
b=list(example['start'])
apply(b,'B',14)
apply(b,'W',61)
ms,vs=example['records'][''.join(b)]
def label(i):
    return 'ABCDEFGH'[i%8]+str(i//8+1)
print('  A B C D E F G H')
for j in range(8):
    print(j+1,' '.join(b[8*j:8*j+8]))
scores=dict(zip(map(label,ms),vs[variant::5]))
print(action,scores,'choice',max(scores,key=scores.get))
print('worst outcome from root',example['expected'][variant][1])
""")
add(
    """
Exhaustively check all legal defences from the root for each archived version. Rows show terminal path count, black and white totals for one worst line, root number, variant (0–4 in menu order), outcome and line. The full recovery and replay used variant 0 after score equality was checked on all 22 states.
""",
    True,
)
add("verify(example)")
add(
    """
## 2 · Exchange the experience

A and B are the intact and refitted checkpoints. The first letter selects the initial state, the second the supplier of the retained trajectory. AA and BB determine their own next experiences. BA and AB receive a copy of the other learner's observations. Every prediction below is an action on one of 512 new positions.

Compare AA with BB, then subtract the mean of the two shared-stream disagreements. The interval uses paired training histories. The 512 examination positions are common to all learners.
""",
    True,
)
add("""
runs=[load(f'exchange/moves-{h}.gz') for h in range(12)]
def diff(r,x,y,j):
    a,b=r[x+str(j)],r[y+str(j)]
    assert len(a)==len(b)==512
    return 100*sum(i!=k for i,k in zip(a,b))/512
def deltas(r,j):
    commonA=diff(r,'on','fixed',j)
    commonB=diff(r,'reverse','own',j)
    own=diff(r,'on','own',j)
    return commonA, commonB, own, own-(commonA+commonB)/2
print('Lesson   Shared A  Shared B   Evolving   Difference [95% interval]')
for j in range(11):
    a,b,o,d=zip(*(deltas(r,j) for r in runs))
    x=st.mean(d)
    radius=2.20098516*st.stdev(d)/12**.5
    assert abs(x-load('exchange/summary.json')[j]['increment'][0])<1e-6
    print(f'{j:6}    {st.mean(a):6.2f}    {st.mean(b):6.2f}    {st.mean(o):6.2f}    {x:6.2f} [{x-radius:5.2f}, {x+radius:5.2f}]')
""")
add(
    """
## 3 · Find a counterexample

Choose a history, lesson and one of the four students. Inspect the first differing decision between the two active learners. Count newly won, recovered and lost guarantees in an independent endgame panel. A difference in moves need not imply a difference in strength.
""",
    True,
)
add("""
h=9
lesson=4
student='on'
r=runs[h]
print('Disagreement by teaching condition, then difference',deltas(r,lesson))
idx=next((i for i,(a,b) in enumerate(zip(r['on'+str(lesson)],r['own'+str(lesson)])) if a!=b),None)
if idx is not None:
    path,x,y=load('exchange/actions.gz')[idx]
    print('Root',idx,'side to play X')
    for j in range(8):
        print(' '.join('X' if x>>i&1 else 'O' if y>>i&1 else '.' for i in range(j*8,j*8+8)))
    print({m:label(r[m+str(lesson)][idx]) for m in ['on','fixed','reverse','own']})
for j,t in enumerate(load('exchange/histories.gz')[h][:lesson+1]):
    print(j,t['skills'][student])
""")
add(
    """
The starting histories were reused. The second study has new opening, experience, menu and examination seeds. It tests whether a small change affects the distribution of later evidence. It does not test the invention of a language, continual improvement in playing strength or transfer to a language model.
""",
    True,
)

if __name__ == "__main__":
    ns = {}
    for c in cells:
        if c["cell_type"] == "code":
            exec("".join(c["source"]), ns)
    notebook = dict(
        cells=cells,
        metadata=dict(
            kernelspec=dict(name="python3", display_name="Python 3", language="python")
        ),
        nbformat=4,
        nbformat_minor=5,
    )
    (root / "Counterfactual.ipynb").write_text(
        json.dumps(notebook, indent=1, ensure_ascii=False) + "\n"
    )

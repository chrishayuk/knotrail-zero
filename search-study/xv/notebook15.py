"""Build the lightweight intervention notebook and run the calculations."""

from pathlib import Path
import json

root = Path(__file__).resolve().parent
env = {"root": root}
cells = []


def add(text, code=False):
    v = dict(
        id=f"calibrate-{len(cells)}",
        metadata={},
        source=text.splitlines(True),
        cell_type="code" if code else "markdown",
    )
    if code:
        exec(text, env)
        v.update(execution_count=None, outputs=[])
    cells.append(v)


add(
    """# Is the challenger worth listening to?
Reconstruct the paired teaching estimates, translate the fixed judge scores, allocate a common intervention budget and verify the attainable ceiling. Run beside this notebook or at the repository root. Python 3.12 and the standard library suffice. Use either independent stream, 0 or 1."""
)
add(
    """from pathlib import Path
import json, gzip
from statistics import mean
if 'root' not in globals():
    root=Path('search-study/xv') if Path('search-study/xv').exists() else Path('.')
def read(name):
    p=root/'results'/name
    return json.loads(gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes())
family='add' # or 'restore' or 'othello'
stream=0
keys=read('offers.json')[family]
stored=read('metrics.gz')[f'{family}-{stream}']
ties=read('ties.json')[f'{family}-{stream}']
budget=len(keys)*32
print(keys,budget)""",
    True,
)
add(
    """## What will change if I switch?
Every teaching disagreement produced two policy continuation pairs and four random continuation pairs. Each family has half the weight. No solver label is used in this calculation. Change the evidence size to see what the judge could have learned earlier."""
)
add(
    """def teaching(key,n):
    d=read(f'teach-{stream}-{key}.gz')
    def points(v):
        return ((mean(v[:2])+mean(v[2:]))/2+1)/2
    off,on=[mean(points(r[-1][i::2]) for r in d['rows'][:n]) for i in range(2)]
    estimated=mean(row[0] for row in d['scores'][:n])
    return off,on,(on-off-estimated)*n/(n+8)
for key in keys:
    a,b,c=teaching(key,32)
    print(key,'incumbent',round(a,3),'challenger',round(b,3),'change',round(b-a,3),'offset',round(c,3))
    assert abs(c-read('offsets.json')[f'{stream}-{key}']['32']['offset'])<1e-12""",
    True,
)
add(
    """## Reallocate without reordering
The prefixes below use the archived tie permutation. Exact outcomes enter only after selection. At inference the live player adds one offset per active proposal. The fixed quota itself is a batch diagnostic."""
)
add(
    """exams=[read(f'exam-{stream}-{key}.gz') for key in keys]
def test(n,method='offset'):
    rows=[]
    for j,(key,exam) in enumerate(zip(keys,exams)):
        a,b,c=teaching(key,max(n,1))
        for i,t in enumerate(exam['trace']):
            f=t[2][7]
            s=f if not n else (f+c if method=='offset' else b-a if method=='gain' else b)
            rows.append((s,f,-ties[j][i],j,i))
    picked=sorted(rows,reverse=True)[:budget]
    counts=[sum(j==k for _,_,_,j,_ in picked) for k in range(len(keys))]
    changes=[]
    for _,_,_,j,i in picked:
        r=exams[j]['proof'][i]
        changes.append((r[2][1]-r[1][1])/2)
    return counts,sum(changes)
for n in [0,1,4,8,16,32,64]:
    result=test(n)
    print(n,*result)
    ref=stored['methods']['offset'+str(n) if n else 'xiv']
    assert result==(ref['quotas'],ref['value'])
print('Just rank terms by average paired gain',test(32,'gain'))
print('Just rank terms by challenger score',test(32,'success'))""",
    True,
)
add(
    """## Hindsight under the same rankings
Consider all ways to distribute the available switches implicitly by dynamic programming. The first k proposals for each term must stay in the original order. A perfect allocator is privileged and unavailable during autonomous learning."""
)
add(
    """front=[0.]
for j,exam in enumerate(exams):
    order=sorted(range(len(exam['trace'])),key=lambda i:(-exam['trace'][i][2][7],ties[j][i]))
    prefix=[0.]
    for i in order:
        r=exam['proof'][i]
        prefix.append(prefix[-1]+(r[2][1]-r[1][1])/2)
    front=[max(front[m-k]+prefix[k] for k in range(max(0,m-len(front)+1),min(m,len(prefix)-1)+1)) for m in range(budget+1)]
print('Maximum at frozen ordering',front[budget])
assert front[budget]==stored['best']['points']""",
    True,
)
add(
    """## What happens on actual turns?
Recount competitive outcomes and guaranteed wins separately. These games use positive estimates, without a batch quota. Changing the batch quota above does not change these recorded players."""
)
add(
    """for kind in ('add','restore'):
    for arm in [1,2,3,5,8]:
        gained=lost=distinct=0
        points=[]
        for h in [102,103]:
            d=read(f'live-{stream}-{h}-{kind}.gz')
            for m,w,n,z in d['roots']:
                gained+=w[arm]>w[0]
                lost+=w[arm]<w[0]
            for totals,counts in d['games']:
                points.append(25*totals[arm])
                distinct+=counts[arm][3]
        print(kind,['off','XIV','XIII','gain','success','safe','one','two','calibrated'][arm],gained,lost,round(mean(points),3),distinct)""",
    True,
)
add(
    """The exam deliberately balances terms and selects disagreements. Live games encounter the original distribution. These measurements cannot establish a minimum sample size across novel computational families."""
)
(root / "Calibration.ipynb").write_text(
    json.dumps(
        dict(
            cells=cells,
            nbformat=4,
            nbformat_minor=5,
            metadata=dict(
                kernelspec=dict(
                    display_name="Python 3", language="python", name="python3"
                )
            ),
        ),
        indent=1,
    )
    + "\n"
)

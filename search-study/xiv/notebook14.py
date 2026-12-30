"""Execute the recorded-data notebook and generate an identical offline copy."""

from pathlib import Path
import json

root = Path(__file__).resolve().parent
env = dict(root=root)
cells = []


def add(s, code=False):
    obj = dict(
        cell_type="code" if code else "markdown",
        metadata={},
        source=s.splitlines(True),
        id=f"transfer-{len(cells)}",
    )
    if code:
        exec(s, env)
        obj.update(outputs=[], execution_count=None)
    cells.append(obj)


add(
    """# Can Zero judge an unfamiliar computation?
The two actions on each six-empty position come from a player before and after enabling a scoring term. Two independent judges estimate the consequences. Neither judge was taught any of the tested terms as a target. Zero XIII learned from one term, Zero XIV from 18. They also differ in histories and amount of teaching. The A/B comparison below uses XIV. The extra comparison excludes history 101 entirely as a test player.

Run in the repository root or beside this notebook. Only Python's standard library is required. All exact values below are for assessment."""
)
add(
    """import gzip, json, random
from pathlib import Path
from statistics import mean
if 'root' not in globals():
    root = Path('search-study/xiv') if Path('search-study/xiv').exists() else Path('.')
def read(file):
    path = root / 'results' / file
    return json.loads(gzip.decompress(path.read_bytes()) if path.suffix == '.gz' else path.read_bytes())
first = sorted(k for k in read('screen.json')['fixtures'] if '-train-' not in k)
extra = sorted(read('extra.json'))
print('Example proposal', extra[0], read('extra.json')[extra[0]])""",
    True,
)
add(
    """## Control the intervention rate
Use the same preassigned tie breaker and quota for each judge. The expected net value of a random subset of size k equals k times the mean of all changes. Change quota to None for the executable positive-mean policy. A win is worth one point, a draw half a point."""
)
add(
    """def compare(file,seed,col=7,quota=.5):
    panel = read(file)['challenge']
    delta = [(r[2][1]-r[1][1])/2 for r in panel['proof']]
    score = [v[2][col] for v in panel['trace']]
    order = list(range(len(delta)))
    random.Random(seed).shuffle(order)
    order.sort(key=lambda j:-score[j])
    chosen = order[:int(len(order)*quota)] if quota is not None else [j for j in order if score[j]>0]
    value = sum(delta[j] for j in chosen)
    avoid = sum(d<0 for d in delta)-sum(delta[j]<0 for j in chosen)
    return dict(accepted=len(chosen),kept=sum(delta[j]>0 for j in chosen),prevented=avoid,net=value,
                lift=100*(value-len(chosen)*mean(delta))/len(delta))
for i in (0,1):
    tests = {k:compare(f'{k}-{i}.gz',193000000+i*1000+j*10) for j,k in enumerate(first) if '-add-' in k}
    avg=mean(v['lift'] for v in tests.values())
    print('AB'[i],len(tests),'terms',sum(v['lift']>0 for v in tests.values()),'positive. Mean',round(avg,3))
    assert abs(avg-read('summary.json')[f'add-{i}']['rank']['expanded']['mean'])<1e-9""",
    True,
)
add(
    """## Replay the six fresh term comparisons
At the same quota, whose ordering does better? Then let each judge set its own intervention rate. Compare the actual points relative to rejecting every change."""
)
add(
    """for quota in (.5,None):
    for col in (7,8):
        rows=[compare(f'extra-{k}.gz',186000000+j,col,quota) for j,k in enumerate(extra)]
        print('quota',quota,'judge',{7:'XIV',8:'XIII'}[col], 'lift', round(mean(r['lift'] for r in rows),3),
              {key:sum(r[key] for r in rows) for key in ['accepted','kept','prevented','net']})""",
    True,
)
add(
    """## Inspect one changed move
Look for a case where the judges disagree and perfect continuation can distinguish the two actions. Reverse the inequality to inspect the opposite kind of disagreement. X is the side to move. The archived column indices below are shown one-based."""
)
add(
    """def inspect_case():
    for k in extra:
        d=read(f'extra-{k}.gz')['challenge']
        for j,(r,t) in enumerate(zip(d['proof'],d['trace'])):
            if r[8][1] < r[9][1]:
                a,b,path=d['rows'][j]
                print(k,'row',j,'XIV and XIII estimates',t[2][7:9])
                for y in reversed(range(6)):
                    print(' '.join('X' if a>>p&1 else 'O' if b>>p&1 else '.' for p in range(8*y,8*y+7)))
                print('1 2 3 4 5 6 7')
                for name,m in [('off',1),('on',2),('XIV',8),('XIII',9)]:
                    print(name,r[m][0]+1,{-1:'loss',0:'draw',1:'win'}[r[m][1]])
                return
inspect_case()""",
    True,
)
add(
    """## Does the ranking translate into stronger play?
Compare ordinary endgames and paired starts. Each guarantee assumes the player continues following the same policy against every legal reply. The role of a term differs by history. Counts across terms describe separate interventions on separate roots."""
)
add(
    """for index,name in [(1,'full'),(3,'half'),(7,'XIV'),(8,'XIII')]:
    gained=lost=0
    scores=[]
    for k in extra:
        data=read(f'extra-{k}.gz')
        for v in data['roots']['proof']:
            gained+=v[index+1][2]>v[1][2]
            lost+=v[index+1][2]<v[1][2]
        scores.extend(25*r[index] for r in data['games']['scores'])
    print(name,'gained',gained,'lost',lost,'score',round(mean(scores),3))""",
    True,
)
add(
    """The equal-count ranking test and the deployed threshold answer different questions. These six terms were deliberately screened for changing moves. This is evidence about the fixed players and the selected proposals. No conclusion about training diversity alone follows."""
)
add(
    """## Separate two kinds of judgement
Fix the number of changes at 256 across six unfamiliar proposals. Give one judge the job of dividing them among terms, and the other the job of choosing which individual positions get the changes. This uses a batch of positions and cannot be deployed unchanged on an individual turn. Try another quota as an exploratory analysis."""
)
add(
    """def exchange(panel,budget=256):
    source=read(f'allocation-{panel}.gz')
    rows=[]
    for key in sorted(source):
        group=source[key]
        rows.extend((key,t[2][8],t[2][7],(r[2][1]-r[1][1])/2)
                    for t,r in zip(group['trace'],group['proof'],strict=True))
    rng=random.Random(188000000+panel)
    rng.shuffle(rows)
    orders=[sorted(rows,key=lambda r:-r[j]) for j in [1,2]]
    points=[]
    for owner in orders:
        counts={key:sum(row[0]==key for row in owner[:budget]) for key in source}
        for chooser in orders:
            picked=[row for key,k in counts.items() for row in [r for r in chooser if r[0]==key][:k]]
            assert len(picked)==budget
            points.append(sum(r[3] for r in picked))
    return points
for i in [0,1]:
    points=exchange(i)
    print('Panel',i,'XIII both, XIII allocation, XIV allocation, XIV both',points)
    assert points==read('allocation.json')[i]['points']""",
    True,
)
(root / "Unseen.ipynb").write_text(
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

"""Build and execute an offline evidence notebook with standard-library Python."""

from pathlib import Path
from textwrap import dedent
import json

cells = []


def add(body, md=False):
    cell = dict(
        cell_type="markdown" if md else "code",
        id=f"change-{len(cells)}",
        metadata={},
        source=dedent(body).strip().splitlines(True),
    )
    if not md:
        cell.update(outputs=[], execution_count=None)
    cells.append(cell)


add(
    """
# When should Zero change?

Use a Python 3.12 kernel from the repository root or this folder. Only recorded evidence is read. Change the policy, history or lesson to inspect a different intervention. Live graph replay and independent board verification are separate commands in reproduce.md.
""",
    True,
)
add(
    """
import json, gzip, hashlib
from statistics import stdev, mean
from pathlib import Path
p=next(path for path in (Path('results'),Path('search-study/x/results')) if (path/'defences.gz').exists() and (path/'timing').is_dir())
def load(name):
    f=p/name
    return json.loads(gzip.decompress(f.read_bytes()) if f.suffix=='.gz' else f.read_bytes())
for directory in ('','timing/','splice/','replication/'):
    for f,expected in load(directory+'lock.json').items():
        assert hashlib.sha256((p/directory/f).read_bytes()).hexdigest()==expected
def ci(v):
    assert len(v)==12
    half=2.20098516*stdev(v)/12**.5
    return tuple(round(x,3) for x in [mean(v),mean(v)-half,mean(v)+half])
"""
)
add(
    """
## Two decisions about one revision

The deferred learner screens on sixteen paired starts. On a later lesson it can confirm on sixteen fresh pairs. Inspect the eight terms, first screen and confirmation. The numbers are half-point differences across games. Each pair has a maximum of four half-points.
""",
    True,
)
add(
    """
h,j=0,9
history=load(f'study-{h}.gz')['rounds']
decision=history[j]['decisions']['defer']
print(decision)
origin=decision['take']
if origin is not None:
    r=history[origin]
    proposal=r['proposals'][r['refs']['defer']]
    print('First screen',r['decisions']['defer']['first'])
    print('Private revision',proposal['trial']['pin'])
    print('New terms',proposal['trial']['terms'][-8:])
"""
)
add(
    """
## Keep the previous player, or deploy?

Change the selected arm to always, predict, behaviour, cautious or defer. Count the identities before and after. A win means that the chosen strategy wins against every legal defence. Each root occurs once within a history.
""",
    True,
)
add(
    """
arm='defer'
def wins(proof,m):
    a=proof['names'].index(m)
    return {i for i,(_,z) in enumerate(proof['rows']) if z[2*a+1]==1}
proof=load(f'proof-{h}.gz')
before=wins(proof,arm+str(j) if j else 'entry')
after=wins(proof,arm+str(j+1))
print(len(before),len(after),'lost',sorted(before-after),'added',sorted(after-before))
duels=[load(f'duels-{i}.gz')['scores'] for i in range(12)]
print('Direct score and interval',ci([25*mean(d[arm]) for d in duels]))
print('Unchanged entry',ci([25*mean(d['entry']) for d in duels]))
"""
)
add(
    """
## Was deferral better than changing just as rarely?

For every history, enumerate the schedules that could have accepted exactly the same number of revisions. Recover the retention effect on two disjoint panels. Average within a history before computing the interval. The second run changes downstream evidence but keeps the inherited players.
""",
    True,
)
add(
    """
for folder in ('followup','replication'):
    gains=[]
    count=0
    for i in range(12):
        q=load(f'{folder}/proof-{i}.gz')
        entry=wins(q,'entry')
        names=[m for m in q['names'] if m.startswith('time')]
        count+=len(names)
        baseline=mean(len(entry-wins(q,m)) for m in names)
        gains.append(baseline-len(entry-wins(q,'defer')))
    print(folder,count,'mean original wins saved and paired interval',ci(gains))
"""
)
add(
    """
## Challenge the most flattering example

Count all eligible histories in hindsight. This is a multiple-selection problem and many schedules are related. Test the selected case separately before interpreting it.
""",
    True,
)
add(
    """
for d in ('followup','replication'):
    print(d,[(i,m,v) for i,r in enumerate(load(d+'/trajectories.gz')) for m,v in r['data'].items()
             if m.startswith('time') and v['loss']==0 and v['direct']>50])
fresh=load('exception/proof-7.gz')
b=wins(fresh,'entry')
a=wins(fresh,'time5')
print('Newly won',sorted(a-b),'lost',sorted(b-a))
print('Direct score on fresh opening pairs',25*mean(load('exception/games.gz')['scores']['time5']))
"""
)
add(
    """
These results test selection among supplied computational proposals in Othello. The experiments share upstream ancestry. The archived endgame verifier never provided teaching evidence. Edit the history to try a counterexample. Use the offline HTML to replay the originally selected revision.
""",
    True,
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
    Path(__file__).with_name("Judgement.ipynb").write_text(
        json.dumps(doc, indent=1, ensure_ascii=False) + "\n"
    )

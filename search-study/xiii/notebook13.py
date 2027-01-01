"""Build and execute the small, standard-library evidence notebook."""

from pathlib import Path
import json

here = Path(__file__).resolve().parent

cells = []
env = {"root": here}


def md(s):
    cells.append(dict(cell_type="markdown", metadata={}, source=s.splitlines(True)))


def code(s):
    exec(s, env)
    cells.append(
        dict(
            cell_type="code",
            execution_count=None,
            metadata={},
            source=s.splitlines(True),
            outputs=[],
        )
    )


md(
    """# Should Zero change its mind?
Each row is a disagreement between two versions of the same policy. The challenger has one extra scoring contribution. A separate learned judge decides whether to change the selected move. Use Python 3.12 from this directory or the repository root. The archived endgame answers enter only during assessment."""
)
code(
    """import json, gzip, random
from pathlib import Path
from statistics import mean, stdev
if 'root' not in globals():
    root = Path('search-study/xiii') if Path('search-study/xiii').exists() else Path('.')
def load(name):
    return json.loads(gzip.decompress((root/'results'/name).read_bytes()))
def contrast(prefix):
    challenge = load(prefix+'-out.gz')['challenge']
    return [(trace[2][7], (pair[2][1]-pair[1][1])/2) for trace, pair in zip(challenge['trace'],challenge['proof'],strict=True)]
pairs = contrast('c-2')
print(len(pairs),pairs[:4])"""
)
md(
    """## Change the intervention
Positive estimates accept. Set threshold to minus infinity to accept all, or infinity to keep the original move. A win is one point, a draw half. Uniform suppression at the same count has an analytical expectation. Neutral changes rarely settle the argument, so both fractions exclude them."""
)
code(
    """def intervene(pairs,threshold=0):
    chosen=[v for s,v in pairs if s>threshold]
    benefit=sum(v>0 for s,v in pairs)
    harm=sum(v<0 for s,v in pairs)
    kept=sum(v>0 for v in chosen)
    prevented=harm-sum(v<0 for v in chosen)
    print(len(chosen),'accepted. Benefits kept',kept,'/',benefit,'Harms avoided',prevented,'/',harm,
          'Net',sum(chosen),'Uniform',round(len(chosen)*mean(v for s,v in pairs),2))
for threshold in (-float('inf'),0,float('inf')):
    intervene(pairs,threshold)"""
)
md(
    """## Check the registered ranking comparison
Select exactly half of the proposals, even when the estimate is negative. Can beating random selection still hurt? Compare the change against keeping every incumbent on Connect Four panel B."""
)
code(
    """for g,i in [('o',0),('o',1),('c',0),('c',1),('c',2)]:
    t=contrast(f'{g}-{i}')
    random.Random(175000003 if i==2 else 171000+100*ord(g)+i).shuffle(t)
    t.sort(key=lambda r:-r[0])
    actual=sum(v for s,v in t[:len(t)//2])
    uniform=sum(v for s,v in t)/2
    print(g,i,'change',actual,'uniform',uniform,'advantage per 100',round(100*(actual-uniform)/len(t),2))"""
)
md(
    """## Inspect a failed override
Follow one of the 36 learned trees using its observed inputs. The judge averages all 36 leaves across three fits. Replace the selection condition to inspect a beneficial override. Feature definitions are in the reproduction guide."""
)
code(
    """data=load('c-2-out.gz')
models=load('c-learn.gz')['models']
j=next(i for i,(s,v) in enumerate(pairs) if s>0 and v<0)
f,m,s,*_=data['challenge']['trace'][j]
def visit(node,verbose=False):
    while 'col' in node:
        k=node['col']
        if verbose: print('feature',k,'observed',round(f[k],4),'threshold',round(node['threshold'],4))
        node=node['left'] if f[k]<=node['threshold'] else node['right']
    return node['value']
print('row',j,'columns',m[0]+1,'to',m[1]+1,'change in exact points',pairs[j][1])
print('one leaf',visit(models[0]['expanded'][0],True))
estimate=mean(visit(t) for model in models for t in model['expanded'])
assert abs(estimate-s[7])<1e-12
print('judge',estimate)"""
)
md(
    """## Follow the whole policy
The separate ordinary roots record whether a fixed policy wins against every legal defence. The same guaranteed wins can disappear later even when the first move agrees. Each competitive score uses both seats per start. The paired intervals condition on these players."""
)
code(
    """def interval(xs):
    mu=mean(xs)
    h=1.9623*stdev(xs)/len(xs)**0.5
    return [round(x,4) for x in (mu,mu-h,mu+h)]
def wins(j):
    return {i for i,r in enumerate(data['roots']['proof']) if r[j+1][2]}
original=wins(0)
for j,name in [(1,'full'),(3,'half'),(7,'judge'),(9,'unanimous')]:
    after=wins(j)
    diff=[100*(int(i in after)-int(i in original)) for i in range(16384)]
    print(name,'gained',len(after-original),'lost',len(original-after),
          'net pp',interval(diff),'score',interval([25*r[j] for r in data['games']]))
assert (len(wins(7)-original),len(original-wins(7)))==(36,12)"""
)
md(
    """## Repeated proposals
Count a lossless step only if it gains at least one guarantee and loses none. The same history appears twice, once on each panel. Repeated observations of the same history do not increase the number of independent training histories."""
)
code(
    """paths=json.loads((root/'results/sequences.json').read_text())
for arm in ['all','positive','selective']:
    steps=[p['path'] for p in paths if p['m']==arm]
    print(arm,'lossless',sum(bool(r['new'] or r['recovered']) and not r['lost'] for path in steps for r in path),
          'longest',max(r['run'] for path in steps for r in path),
          'final net by panel',[p[-1]['added']-p[-1]['missing'] for p in steps])"""
)
md(
    """The judge has seen examples from only one update per game. The fresh positions test those fixed updates. Replaying ten other updates does not retrain the judge or establish generality. See REPRODUCE.md for native replay and the independent Python reconstruction."""
)
for i, c in enumerate(cells):
    c["id"] = f"judge-{i:02}"
(here / "Judgement.ipynb").write_text(
    json.dumps(
        dict(
            cells=cells,
            metadata=dict(
                kernelspec=dict(
                    display_name="Python 3", language="python", name="python3"
                )
            ),
            nbformat=4,
            nbformat_minor=5,
        ),
        indent=1,
    )
    + "\n"
)

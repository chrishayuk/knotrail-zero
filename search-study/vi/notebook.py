"""Author a portable, unexecuted notebook, also runnable as a plain Python audit."""

import json
from pathlib import Path
from textwrap import dedent
from contextlib import chdir
import sys

directory = Path(__file__).resolve().parent


def notebook(items):
    cells = []
    for i, (kind, body) in enumerate(items):
        text = dedent(body).strip()
        cell = dict(
            cell_type=kind,
            id=f"step-{i + 1}",
            metadata={},
            source=text.splitlines(True),
        )
        if kind == "code":
            cell.update(outputs=[], execution_count=None)
        cells.append(cell)
    return dict(
        cells=cells,
        nbformat=4,
        nbformat_minor=5,
        metadata={
            "kernelspec": dict(
                name="python3", language="python", display_name="Python 3"
            )
        },
    )


def write(name, items):
    f = directory / (name + ".ipynb")
    d = notebook(items)
    if "build" in sys.argv:
        f.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
    assert json.loads(f.read_text()) == d
    env = {}
    with chdir(directory):
        for cell in d["cells"]:
            if cell["cell_type"] == "code":
                exec(compile("".join(cell["source"]), str(f), "exec"), env)


def md(s):
    return ("markdown", s)


def code(s):
    return ("code", s)


start = code("""
from pathlib import Path
import hashlib
import sys
import gzip
here=Path.cwd()
if not (here/'measure.py').is_file():
    here=here/'search-study/vi'
sys.path.insert(0,str(here.resolve()))
from measure import load  # noqa: E402
""")


def intervention():
    write(
        "One-edge",
        [
            md("""# One edge, two futures

 Can an unused feature list change the way a player learns? These two copies came from the same saved repository. The teacher had finished. Both copies had 32 games for learning and another 16 for private qualification. A previous fit had stored pairs of feature identifiers. We can remove the graph link to this list while leaving the move scorer untouched.

 This notebook uses the Python standard library and files in the Zero checkout. The saved interventions were executed by native Knotrail. We will check their outcomes with a second interpreter. Neither interpreter calls a search teacher. The examples were picked **after** evaluation.
 """),
            start,
            code("""
 from inspect_case import case
 k=0
 saved=load('reopen-0.json')
 assert hashlib.sha256(gzip.decompress((here/'results/entry-0-P.gz').read_bytes())).hexdigest()==saved['initial']
 source=load('run-0-source-36.json.gz')[-1]
 signals=list(dict.fromkeys((t[1],t[2]) for t in source['terms']))
 print(len(signals),'addresses',signals)
 """),
            md("""### Cut the link before the next lesson

 Node 520 supplies candidate priorities to proposal node 510. The move output at 509 does not read 520. The earlier model's weights are absent. A means the branch without access. P means the branch with priorities. The graph pins change after surgery. Compare hashes of **score vectors** on retained data, which have the same meaning across both ancestries."""),
            code("""
 direct={m:load(f'run-0-{m}-32.json.gz')for m in ('A','P')}
 cut=load('edge.json.gz')['0']
 assert direct['A'][0]['digest']==direct['P'][0]['digest']
 for m,name in [('A','vi-cut'),('P','vi-retain')]:
    assert [item[1]for item in cut[name]]==[s['digest']for s in direct[m][1:]]
    print(name, 'cycle 1 proposals', [t[:2]for t in direct[m][1]['offer']])
 print('Different subsequent vectors',sum(x[1]!=y[1]for x,y in zip(*cut.values())))
 """),
            md("""### Replace the list and replay a board

 Switch **use_list** and try later cycles. F2 is the only winning first move on board 401. A guaranteed outcome also requires every subsequent choice of the fixed policy to survive all legal replies. The solver only checks the result."""),
            code("""
 use_list=True
 cycle=2
 game=case(k,401)
 def coord(m):
    return 'pass' if m==64 else 'ABCDEFGH'[m%8]+str(m//8+1)
 print('  A B C D E F G H')
 for i in range(8):
    print(i+1,' '.join(game['board'][8*i:8*i+8]))
 print('Black to move. Exact values', {coord(m):v for m,v in game['truth'].items()})
 def show(g,use_list,cycle):
    d=g['arms']['P' if use_list else 'A'][cycle]
    t=d['tree']
    print('Cycle',cycle,'access',use_list,coord(d['choice']),'worst margin',t['swing'],'leaves',t['ends'])
    print('Worst line', list(map(coord,t['line'])))
    return t['v']
 show(game,use_list,cycle)
 show(game,not use_list,cycle)
 """),
            md("""### Try to break the claim

 On board 349 cutting the link should help. On 218 it delays a win. On 401 investigate whether the win survives cycle six. Symbols represent the worst outcome under the player's fixed policy."""),
            code("""
 for i in [401,349,218]:
    g=case(0,i)
    print('Board',i)
    for arm,states in g['arms'].items():
        print(arm, ' '.join({1:'W',0:'D',-1:'L'}[s['tree']['v']]for s in states))
    assert [g['arms'][m][2]['tree']['v'] for m in ('P','A')]==([-1,1]if i==349 else [1,-1])
 assert game['arms']['P'][6]['tree']['v']==-1
 """),
            md("""### Beyond three examples

 Use all 1,024 boards to count old wins retained, old wins lost, recoveries and wins never seen earlier in a run. These are complete strategies for six-empty positions. Their prevalence depends on the test distribution."""),
            code("""
 from measure import check
 proof=check(0)
 for arm in ('A','P'):
    def won(t):return {i for i,v in enumerate(proof[f'{arm}.{t}'][1])if v}
    initial=prev=seen=won(0)
    print(arm,'cycle  held  missing  lost now  back  first  current')
    for i in range(1,11):
        now=won(i)
        print(i,len(initial&now),len(initial-now),len(prev-now),len((now-prev)&seen),len(now-seen),len(now))
        seen=seen|now
        prev=now
 """),
            md("""### Reopen the real graph

 The above intervention selects recorded branches and independently executes their learned scores. To repeat the surgery in a new native process, build the learner and run `python3 search-study/vi/ablate.py` from the repository root. This copies the saved checkpoints into temporary directories. The rejected proposals and restored pins are checked without reading an assessment outcome. See [reproduction instructions](reproduce.md) and the second notebook for the independent transfer test."""),
        ],
    )


def reuse():
    write(
        "Earlier-learning",
        [
            md("""# Does remembering what to try help the next learner?

 Compare the same base player with and without access to an old discovery list. P has the list, A has the same candidate space and budget without the list. This notebook reconstructs the paired experiment from saved feature addresses, scores and games. It needs only Python 3.10+ and this checkout. Use an ordinary Python kernel with assertions enabled.
 """),
            start,
            md("""### What crosses the task boundary?

 The first scorer was fitted in a different stream. Keep accepted pairs in order, dropping repeats and all weights. The new model starts at exactly the same action scores either way. Inspect any of the 36 runs by changing **k**."""),
            code("""
 k=0
 # Verify the compact record against the freeze manifest.
 frozen=load('confirm/freeze.json')
 f=here/'results/confirm'/f'h{k}-P.gz'
 assert hashlib.sha256(f.read_bytes()).hexdigest()==frozen[f.name]
 assert gzip.decompress(f.read_bytes()).startswith(b'[')
 def fit(k,m):
     return load(f'confirm/h{k}-{m}.gz')
 def priority(k,m):
     t=fit(k,m)[-1]['terms']
     return list(dict.fromkeys((r[1],r[2]) for r in t))[:32]
 print('Accepted pairs',priority(k,'prior'))
 for m in ['A','P']:
     run=fit(k,m)
     print(m,'initial',run[0]['digest'][:12],'cycle 2',run[2]['digest'][:12])
     print('First proposals', [r[:2]for r in run[1]['offer']])
     assert not run[0]['terms'] and run[1]['n']+run[2]['n']==128
 """),
            md("""### Test the reversible cut

 Restoring the link **before** learning should restore P. Check the score vector hashes after every cycle against the experiment where the original P graph was physically edited. These comparisons establish identity on the scored development inputs. A different graph pin is expected when the ancestry differs."""),
            code("""
 edges=load('confirm/edge.json.gz')
 for h in range(36):
     assert fit(h,'A')[0]['digest']==fit(h,'P')[0]['digest']
     for m,tag in [('A','vi-cut'),('P','vi-retain')]:
         assert [s['digest']for s in fit(h,m)[1:]]==[x[1]for x in edges[str(h)][tag]]
 print('Verified 36 histories × two interventions × ten cycles')
 """),
            md("""### Replay one paired start

 Use the separate array-board rules. The game records use hexadecimal move bytes. 64 is a pass. Each start is played twice with the same Zero policy. Here **seat=0** means Zero is Black."""),
            code("""
 sys.path.insert(0,str((here.parents[1]/'search-study/othello-replay').resolve()))
 from panel import apply,options,start
 i=0
 series=load(f'confirm/games-{k}.gz')
 scores=load('confirm/margins.json.gz')
 prefix=load(f'confirm/o-{k}.gz')[i][0]
 def replay(m,seat):
    route=bytes.fromhex(prefix+series['rows'][2*i+seat][series['names'].index(m)])
    b=start()
    for turn,pos in enumerate(route):
        apply(b,'BW'[turn%2],pos)
    assert not any(options(b,t)for t in 'BW')
    margin=(b.count('B')-b.count('W'))*(-1)**seat
    assert margin==scores[str(k)][m][2*i+seat]
    return margin
 for m in ('P.2','A.2','S.2'):
    print(m, 'signed disc margins',replay(m,0),replay(m,1))
 """),
            md("""### What was the effect across teaching histories?

 First average the two seat outcomes, then the 128 openings in each history. Give each independent learner and its own opening panel one vote. Compare P and A after two cycles, as registered for these new panels. The three base policies are reused. Inference is conditional on that common starting material."""),
            code("""
 from statistics import mean
 from measure import interval
 def points(x):return (1+(x>0)-(x<0))/2
 def score(h,m):
    v=scores[str(h)][m]
    assert len(v)==256
    return 100*mean((points(x)+points(y))/2 for x,y in zip(v[::2],v[1::2]))
 def compare(a,b):
    diff=[score(h,a)-score(h,b)for h in range(36)]
    return [interval(x)for x in (diff[:18],diff[18:],diff)],sum(x>0 for x in diff)
 for m in ['A.2','P.2','S.2','Q.2','A.10','P.10']:
    print(m,round(mean(score(h,m)for h in range(36)),3))
 for a,b in [('P.2','A.2'),('P.10','A.10'),('P.2','S.2'),('P.2','Q.2')]:
    effects,wins=compare(a,b)
    print(a,b,'[gain, low, high] in points',effects,'positive',wins)
    stored=load('confirm/comparisons.json.gz')[a+'-'+b]
    assert effects==[s['learner_panel']for s in stored]
 """),
            md("""### Challenge the explanation

 S scans all 1,056 candidates every round. Q takes addresses learned with shuffled old targets. Both can reduce the apparent benefit. Q also has a different list length. A separate lifetime study compares equal lengths for a fixed library. Try moving **cycle** from 2 to 10 and check the consequences on individual six-empty boards."""),
            code("""
 from measure import check
 cycle=10
 d=check(k,True)
 def victories(m,t):return {i for i,z in enumerate(d[f'{m}.{t}'][1])if z}
 for m in ['P','A']:
    old=victories(m,0)
    new=victories(m,cycle)
    print(m, 'held',len(old&new),'missing',len(old-new),'added',len(new-old))
    print('Examples of losses',sorted(old-new)[:8])
 """),
            md(
                """The original visit-share endpoint failed. This separate test was registered after the first competitive observations. Being stronger early against this opponent does not show that the eventual policy will be stronger, that the old teaching was free or that old capabilities were preserved. The [protocol](confirmation.md) and [reproduction guide](reproduce.md) include scope, cost and commands for re-running graph edits."""
            ),
        ],
    )


def cube():
    write(
        "Eight-boards",
        [
            md("""# The score the earlier graph couldn't express

History 6, player D, block 10. A deterministic examiner found a prefix of a legal Othello game with three successive binary choices. All eight resulting boards allow both D2 and A5 as the next move. Can any linear combination of the 1,056 starting features and the 112 earlier acquired terms reproduce the new change in the A5 minus D2 margin? This example was selected retrospectively. It tests exact scores, not the best move or strength.

Run from the repository root or the notebook directory. No fitting, model download, solver or native build is needed."""),
            code(start[1].replace("import hashlib", "").replace("import gzip", "")),
            code("""
from inspect_case import evaluate, observe
from score import replay
from witness import diff, basis
case = next(r for r in load("certificates.json.gz") if r['k']==6 and r['depth']==3)
run = load("run-6-D-32.json.gz")
before, after = [r["terms"] for r in run[-2:]]
assert len(before)==112 and after[:112]==before
a,b = case["moves"]
assert (a,b)==(11,32)
def position(i):
    path=case["prefix"]+[case["choices"][2*j+((i>>j)&1)] for j in range(3)]
    cells, side = replay(bytes(path).hex())
    return ''.join(cells),side
worlds=[position(i) for i in range(8)]
print("Moves",case['choices'], "indices 0 to 63 in row order")
for i,(board,side) in enumerate(worlds):
    marks = observe(board,side,1)
    assert a in marks and b in marks
    print(i,side,board)
"""),
            md("""## Choose a board

Change the index from 0 to 7. The least significant bit selects the first move. The next two bits select the next two moves. Lowercase letters mark the two alternatives we compare."""),
            code("""
index = 5
board,side = worlds[index]
print(" ",*'ABCDEFGH')
for row in range(8):
    print(row+1,*['a' if j==a else 'b' if j==b else board[j] for j in range(row*8,row*8+8)])
print(side,'to play')
"""),
            md("""## Test every possible reweighting at once

Take the signed sum with coefficients **+ − − + − + + −**. If a column has signed sum zero then any multiple of it does too. Any sum of such columns still has zero signed sum. Check the original features and each earlier activation separately, including terms whose fitted weight is zero. Hold the IV scorer and learned marks fixed."""),
            code("""
def columns(board,side,terms):
    u,v=[observe(board,side,1)[i][1] for i in (a,b)]
    def activations(mask):
        values={0:1}
        for n,left,right,_,parent,_ in terms:
            values[n]=(mask[left]&mask[right]).bit_count() if values[parent] else 0
        return values
    x,y=activations(u),activations(v)
    return [(v[left]&v[right]).bit_count()-(u[left]&u[right]).bit_count() for left,right in basis]+[y[t[0]]-x[t[0]] for t in terms]
contrast = [diff(c) for c in zip(*(columns(board,side,after) for board,side in worlds),strict=True)]
assert len(basis)==1056 and not any(contrast[:1056+112])
nonzero = [(row[0],v,row[-1]) for row,v in zip(after,contrast[1056:],strict=True) if v]
print("Original plus previous columns with zero contrast",1056+len(before))
print("Nonzero (term, contrast, weight)",nonzero)
assert nonzero==[(1380,-2,-7668)]
"""),
            md("""## Intervene

Mute a weight or bypass its condition. Muting a weight leaves the earlier activation available to its descendants. The base scorer is subtracted in both cases. The unit is one millionth of a score point."""),
            code("""
def test(node=None, bypass=False):
    terms=[t.copy() for t in after]
    for t in terms:
        if t[0]==node:
            if bypass:
                t[3:5]=[-1,0]
            else:
                t[-1]=0
    result=[]
    for board,side in worlds:
        s=evaluate(board,side,1,terms)
        result.append(s[b][0]-s[a][0]-s[b][1]+s[a][1])
    return result
print("Intact",test())
assert test()==case["learned"] and diff(test())==15336
for node in [1064,1340,1372,1380]:
    print(node,"muted",diff(test(node)),"unconditional",diff(test(node,True)))
assert diff(test(1380))==diff(test(1380,True))==0
assert diff(test())==15336
"""),
            md("""## Does that protect a win?

Use the separate recorded intervention panel. Each comparison covers the same 1,024 six-empty roots. A win requires the frozen policy to win against every legal defence. Compare muting the score with removing the condition. Re-running the panel requires the native examiner."""),
            code("""
events=load("causal.json.gz")["6-1380"]["events"]
for mode in ["mute-1380","bypass-1380"]:
    print(mode, {k:len(v) for k,v in events[mode].items()})
"""),
            md(
                """Muting the new term changes two first choices here and costs no guaranteed win. Removing its condition loses four guarantees and gains one. The last gate matters to the signed sum. Bypassing either earlier gate individually leaves that sum unchanged. This demonstrates a limit on a fixed linear span. It does not establish a minimum of four layers, an inability to choose a particular move, the invention of iteration, or a general competitive advantage. Try the other histories in the certificate file. Two of the twelve searches found no such example."""
            ),
        ],
    )


if __name__ == "__main__":
    intervention()
    reuse()
    cube()

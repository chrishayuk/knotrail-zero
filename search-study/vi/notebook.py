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


if __name__ == "__main__":
    intervention()

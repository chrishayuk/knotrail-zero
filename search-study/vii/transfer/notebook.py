"""Generate and execute the lightweight notebook. No network or training."""

import ast
import json
from pathlib import Path
from textwrap import dedent

folder = Path(__file__).resolve().parent
cells = []


def cell(text, kind="code"):
    c = dict(
        cell_type=kind,
        source=dedent(text).strip().splitlines(keepends=True),
        id="case-" + str(len(cells)),
        metadata={},
    )
    if kind == "code":
        c.update(execution_count=None, outputs=[])
    cells.append(c)


cell(
    """
# What did the child learn to depend on?

A recorded Zero VII intervention, using only the Python standard library. Run the cells in order. They recompute effects from recorded disc margins and exact examination traces. Rebuilding the Rust player and playing games again is a separate step in reproduce.md.

## Keep the priorities, vary the inherited weights

Each history has 64 paired openings, Othello with both colours against UCT 100. The four coefficients in a schedule indicate how much of the original weight was present before each block, in thirds. Change the two policies below. The on and off suffixes switch the old coefficients at play time while retaining everything learned since.
""",
    "markdown",
)
cell("""
from pathlib import Path
import gzip, json, statistics as st
root=next(p for p in [Path('.'),Path('search-study/vii/transfer')] if (p/'results/w-lock.json').is_file())
def load(name):
    return json.loads(gzip.decompress((root/'results'/name).read_bytes()))
def score(row):
    assert len(row)==128
    return st.mean(100 if d>0 else 50 if d==0 else 0 for d in row)
def compare(panel,left,right):
    d=[score(r[left])-score(r[right]) for r in panel]
    t={12:2.20098516,36:2.03010793}[len(d)]
    x=st.mean(d)
    w=t*st.stdev(d)/len(d)**0.5
    print(left,'minus',right,'%.2f pp [%.2f, %.2f]' % (x,x-w,x+w))
w=load('w/margins.gz')
for s,weights in [('none','0000'),('full','3333'),('taper','3210'),('abrupt','3300')]:
    print(s,weights, [round(st.mean(score(r[s+'.'+mode]) for r in w),2) for mode in ('off','on')])
compare(w,'taper.off','none.off')
compare(w,'taper.off','abrupt.off')
compare(w,'full.on','full.off')
""")
cell(
    """
## Was a new use of an earlier discovery helpful?

The certificate establishes that the original term produced a distinction outside a particular additive representation. It says nothing about transfer. Find all direct children of those 14 parents. The study matched opportunities across strategies. Each parent can recur across strategies or receive multiple coefficient updates.
""",
    "markdown",
)
cell("""
rows=load('r/lineage.gz')
for field in ['slots','offers','children']:
    print(field,sum(len(r[field]) for r in rows),'across',len({(r['h'],r['node']) for r in rows if r[field]}),'parents')
cases=[r for r in rows if r['children']]
for i,r in enumerate(cases):
    print(i,'source node',r['node'],'task',r['h'],'method',r['arm'],'import index',r['index'],'child terms',r['children'])
p=load('r/margins.gz')
compare(p,'future','flat')
compare(p,'future','random')
compare(p,'descendant','flat')
""")
cell(
    """
## Intervene

Change case between 0 and the last printed index. Set edit to 'release' to execute the children unconditionally, or 'mute' to set their weights to zero. A third option 'restore' returns to the original recorded model. The stored proof fixes the learner at each decision and tries every legal reply by the opponent. A win is +1, a draw 0 and a loss −1. This is replay of separate native executions. No new search is run here.
""",
    "markdown",
)
cell("""
case=0
edit='release'
r=cases[case]
h,m,node=r['h'],r['arm'],r['node']
records=load(f'r/links-{h}.gz')
intact=records[m]
after=intact if edit=='restore' else records[f'{m}.{node}.{edit}']
def wins(v):
    return {i for i,(_,z) in enumerate(v) if z==1}
lost=wins(intact)-wins(after)
gained=wins(after)-wins(intact)
if edit=='restore':
    assert not lost and not gained
else:
    assert lost==set(r[edit]['needs']) and gained==set(r[edit]['hurts'])
print('Wins lost after edit',sorted(lost),'wins gained',sorted(gained))
differences=sorted(lost|gained) or [i for i,(a,b) in enumerate(zip(intact,after)) if a!=b]
print('First affected roots',differences[:10])
""")
cell(
    """
## Inspect a root

Enter any index 0–511. The board is relative to the side to play (X). The exact first-move outcomes allow perfect subsequent play by both sides. The fixed player can subsequently spoil a perfect first move. A changed guarantee can therefore have an identical first move. Examples illustrate mechanisms. Use paired results across all histories for comparisons.
""",
    "markdown",
)
cell("""
index=differences[0] if differences else 0
path,x,y=load('r/end.json.gz')[index]
assert not x&y and (x|y).bit_count()==58
def square(i):
    return 'ABCDEFGH'[i%8]+str(i//8+1)
print('  A B C D E F G H')
for j in range(8):
    print(j+1,' '.join('X' if x>>i&1 else 'O' if y>>i&1 else '.' for i in range(8*j,8*j+8)))
raw=load(f'r/proof-{h}.gz')['rows'][index][0]
truth=dict(zip(raw[::2],raw[1::2]))
for label,(a,v) in [('intact',intact[index]),(edit,after[index])]:
    assert v<=truth[a]
    print(label,square(a),'perfect continuation',truth[a],'actual fixed policy',v)
""")
cell(
    """
## Verify all replies for four illustrative interventions

Change the root to 22, 153, 307 or 296. At root 296 the learned ranking selected a child conditioned on Zero VI node 1370. Both edits change the worst case from a win to a loss. At 307 the same link that protected 22 and 153 prevents a win.

The notebook uses the archived raw move scores for each model, with alternating triples for intact, unconditional and silent. It enumerates every opponent reply including forced passes and scores terminal boards itself. Columns are terminal paths, black discs, white discs, root, model (0 intact, 1 unconditional, 2 silent), worst outcome and one line producing it. No Rust installation is needed.
""",
    "markdown",
)


def function(file, name):
    text = file.read_text()
    node = next(
        n
        for n in ast.parse(text).body
        if isinstance(n, ast.FunctionDef) and n.name == name
    )
    return ast.get_source_segment(text, node)


web = folder.parents[2] / "search-study/othello-replay"
cell(
    "\n\n".join(
        [
            function(web / "parity.py", "flips"),
            function(web / "panel.py", "options"),
            function(web / "panel.py", "apply"),
            function(folder / "continuation.py", "verify"),
        ]
    )
)
cell("""
root_id=296
examples=load("r/continuations.gz")
example=next(t for t in examples if t["root"]==root_id)
print("Parent",example["node"],"side",example["side"])
verify(example)
""")
cell(
    """
## Was the dependency avoidable by fitting again?

Reopen the original retained task and give the same proposed coordinates to the learner with one parent assignment removed. The last two models below are the resulting refit and the same refit with that assignment restored only during play. Compare the four combinations and the extra mute control. Every first move is G2. These are selected cases from three histories, so no population advantage follows.
""",
    "markdown",
)
cell("""
joint=load("cuts/joint.gz")
verify(joint)
print("intact, released, muted, refitted, reattached", joint["expected"])
models=load("cuts/future/results-9.gz")
a,b=(set(models[k]["wins"]) for k in ["intact","off"])
print("Gained with this assignment",sorted(a-b),"lost",sorted(b-a))
""")
cell(
    """
## Scope

The retained teaching histories are shared with earlier experiments. Fresh openings give a new evaluation, not new independent training histories. Children were admitted as part of eight-term updates. A successful edit attributes behaviour to the edited link or terms in that fitted context. A causal claim about a specific alternative learning trajectory would require refitting with that parent withheld and its slots reassigned.
""",
    "markdown",
)


if __name__ == "__main__":
    env = {}
    for c in cells:
        if c["cell_type"] == "code":
            exec("".join(c["source"]), env)
    obj = dict(
        cells=cells,
        metadata={
            "kernelspec": dict(
                name="python3", display_name="Python 3", language="python"
            )
        },
        nbformat=4,
        nbformat_minor=5,
    )
    (folder / "Inheritance.ipynb").write_text(
        json.dumps(obj, indent=1, ensure_ascii=False) + "\n"
    )

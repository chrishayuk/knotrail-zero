"""Independent move replay for the recovered case. No training uses this audit."""
from pathlib import Path
import json
import sys
from functools import lru_cache

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[1]) if len(sys.argv)>1 else ROOT / "results/strategy"
terms=[]
for row in (ROOT/"results/future/average-2.policy").read_text().splitlines():
    _,weight,_,*cells=row.split()
    terms.append((float(weight),[tuple(map(int,c.split(","))) for c in cells]))
rules=[]
for row in (OUT/"rules-2.txt").read_text().splitlines():
    if row.startswith("Sequence "):
        _,a,b,c,w=row.split()
        rules.append((int(a),int(b),int(c),float(w)))
assert len(rules)==32


def legal(s):
    return [x for x in range(7) if not (s[0]|s[1]) & (1<<(40+x))]


def landing(s,x):
    return next(1<<(8*y+x) for y in range(6) if not (s[0]|s[1]) & (1<<(8*y+x)))


def play(s,x):
    return s[1],s[0]|landing(s,x)


def won(stones):
    for d in (1,7,8,9):
        p=stones & (stones>>d)
        if p & (p>>(2*d)):
            return True
    return False


def hit(s,bit,index):
    y,x=divmod(bit.bit_length()-1,8)
    for dy,dx,mask in terms[index][1]:
        a,b=x+dx,y+dy
        if not (0<=a<7 and 0<=b<6):
            status=8
        else:
            cell=1<<(b*8+a)
            status=2 if s[0]&cell else 4 if s[1]&cell else 1
        if mask & status == 0:
            return False
    return True


@lru_cache(maxsize=24000)
def base(s,b):
    z=0.
    for i,(w,_) in enumerate(terms):
        if hit(s,b,i):
            z+=w
    return z


def scores(s,old,exclude=()):
    gates=[]
    if old:
        middle=old[1],s[0]
        for i,(a,b,c,w) in enumerate(rules):
            if i not in exclude and hit(old,s[0]^old[0],a) and hit(middle,s[1]^old[1],b):
                gates.append((c,w))
    values={}
    for m in legal(s):
        b=landing(s,m)
        z=base(s,b)
        for c,w in gates:
            if hit(s,b,c):
                z+=w
        values[m]=z
    return values


def choose(s,old,exclude):
    v=scores(s,old,exclude)
    return max(v,key=v.get)


paths={}
for row in (OUT/"changed.txt").read_text().splitlines():
    if row.startswith("2 0 "):
        _,_,name,turn,mine,theirs,m=row.split()
        paths.setdefault(name,[]).append(((int(mine),int(theirs)),int(m)))
assert set(paths)=={"Base","Sequence","Without-9","Without-28"}
variants={"Base":range(32),"Sequence":(),"Without-9":(9,),"Without-28":(28,)}
for name,path in paths.items():
    prev=None
    for s,m in path:
        assert choose(s,prev,variants[name])==m
        prev=s
start,first=paths["Sequence"][0]
now,second=paths["Sequence"][1]
middle=play(start,first)
actual=next(x for x in legal(middle) if play(middle,x)==now)
assert won(play(*paths["Sequence"][-1])[1])


# Check the fixed policy against a branching opponent. A single counterexample
# disproves a guarantee. Exhaustively verify all lines before reporting a win.
@lru_cache(maxsize=50000)
def guaranteed(old,s,excluded):
    if won(s[1]) or not legal(s):
        return False,()
    action=choose(s,old,excluded)
    t=play(s,action)
    if won(t[1]):
        return True,()
    if not legal(t):
        return False,(action,)
    for reply in legal(t):
        result,path=guaranteed(s,play(t,reply),excluded)
        if not result:
            return False,(action,reply)+path
    return True,()


def board(s):
    return ''.join("X" if s[0]&(1<<(y*8+x)) else "O" if s[1]&(1<<(y*8+x))
                   else "." for y in reversed(range(6)) for x in range(7))


cases=[]
for x in legal(middle):
    s=play(middle,x)
    for name,excluded in variants.items():
        values=scores(s,start,excluded)
        win,line=guaranteed(start,s,tuple(excluded))
        m=max(values,key=values.get)
        print(x+1,name,m+1,win,[a+1 for a in line])
        cases.append(dict(reply=x+1,name=name,board=board(s),move=m+1,win=win,
                          line=[a+1 for a in line],scores=[values.get(j) for j in range(7)]))
print("observed reply",actual+1,"first choice",first+1)

# Preserve the independently reproduced counterexamples as an offline viewer.
for case in cases:
    t=play(middle,case["reply"]-1)
    for turn,mv in enumerate(case["line"]):
        assert mv-1 in legal(t)
        if turn%2==0:
            assert not won(t[1])
        t=play(t,mv-1)
        if turn<len(case["line"])-1:
            assert not won(t[1])
    if not case["win"]:
        assert (won(t[1]) and len(case["line"])%2==0) or not legal(t)
assert all(not c["win"] for c in cases)
page="""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Knotrail Zero · A recovered move</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f6f4ed;color:#192e39;font:16px/1.48 system-ui,sans-serif}main{max-width:1020px;margin:auto;padding:5vw 3vw}header{font:600 13px monospace;letter-spacing:1px;color:#13695d}h1{font:normal clamp(34px,5vw,60px)/1.05 Georgia;margin:22px 0 10px}h2{font-size:17px;margin:5px 0 10px}p{max-width:760px}article{display:grid;grid-template-columns:1fr 1fr;gap:4%;align-items:center;margin:36px 0}.grid{display:grid;grid-template-columns:repeat(7,1fr);text-align:center;gap:6px}.board{border-radius:17px;background:#173641;padding:14px}.stone{aspect-ratio:1;border-radius:100%;background:#ecf1ef;display:grid;place-items:center;color:#173641;font-size:clamp(12px,2vw,20px);font-weight:700}.X{background:#62dbc1}.O{background:#fab86f}.pick{background:transparent;color:white;border:2px dashed #62dbc1}.nums{padding:8px 14px;font:600 14px monospace}.legend{display:flex;gap:20px;justify-content:center;font-size:14px}.legend b{border-radius:50%;padding:3px 7px}button{color:inherit;font:inherit;background:transparent;padding:8px;border:1px solid #8da19f;border-radius:8px;cursor:pointer}button[aria-pressed=true]{color:white;background:#14695d;border-color:#14695d}button:disabled{opacity:.4;cursor:auto}.options{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:20px}.options button{font-size:14px}.result{font-size:24px;font-weight:bold;margin:16px 0 5px}.small{font-size:14px;color:#455c60}.proof{background:#fff;padding:24px;border-radius:16px;border:1px solid #d4ddd7}#line{font:bold 16px/2 monospace;overflow-wrap:anywhere}.key{border-bottom:3px solid #13b394}.other{border-bottom:3px solid #f1a347}#values{font:14px monospace}footer{margin-top:28px;color:#516565;font-size:13px}@media(max-width:720px){article{display:block}.legend{margin-bottom:28px}main{padding:6vw}}
</style>
<main><header>KNOTRAIL ZERO &nbsp; / &nbsp; RETAIN-021 &nbsp; / &nbsp; SEED 2 · CASE 0</header>
<h1>One move recovered.<br>Can Zero finish the game?</h1>
<p>Zero opened this test in column 3. The benchmark opponent played column 4. With both learned relationships active, Zero chose column 4 next and won on the recorded line. Remove either relationship and its choice changes.</p>
<article><section><div class="grid nums" id="numbers"></div><div class="grid board" id="board"></div><p class="legend"><span><b class="X">X</b> Zero</span><span><b class="O">O</b> Opponent</span><span>↓ Next move</span></p></section>
<section><h2>Change the opponent’s reply</h2><div class="grid" id="replies"></div><p class="small">Column 5 is full. Column 4 was the recorded reply.</p>
<h2>Change Zero’s computation</h2><div class="options" id="models"></div>
<div aria-live="polite"><div class="result" id="choice"></div><p id="values"></p><p id="note"></p></div>
</section></article>
<section class="proof"><h2>A legal defence that defeats this policy</h2>
<p>Starting from the board above, the columns below alternate between <span class="key">Zero</span> and <span class="other">the opponent</span>. Each choice by Zero comes from the selected policy.</p>
<div id="line"></div><p class="small">For every legal first reply, at least one later defence prevents Zero from winning. The benchmark sampled just one line.</p></section>
<footer>Columns are numbered 1–7. Scores are additive policy outputs. Relationships 9 and 28 link different earlier patterns to the same reply pattern and current-move pattern. The base policy omits all 32 learned relationships. The displayed positions and scores are computed offline.</footer></main>
<script>
const cases=DATA, el=id=>document.getElementById(id);
let reply=4,model="Sequence";
function button(parent,label,key,fn){const b=document.createElement("button");b.textContent=label;b.dataset.key=key;b.onclick=fn;el(parent).append(b);return b}
for(let i=1;i<=7;i++){const label=document.createElement('div');label.textContent=i;el('numbers').append(label);button("replies",i,i,()=>{reply=i;render()}).disabled=i===5}
for(const [v,l] of [["Sequence","Both active"],["Without-9","Remove 9"],["Without-28","Remove 28"],["Base","Base policy"]])button("models",l,v,()=>{model=v;render()});
function render(){
const c=cases.find(x=>x.reply===reply&&x.name===model);
for(const id of ["models","replies"])for(const b of el(id).children)b.setAttribute("aria-pressed",String(b.dataset.key===String(id==="models"?model:reply)));
const grid=el("board");grid.replaceChildren();let target=c.move-1;
while(target+7<42&&c.board[target+7]===".")target+=7;
[...c.board].forEach((v,i)=>{const d=document.createElement("div");d.className="stone "+(i===target?"pick":v);d.textContent=i===target?"↓":v==="."?"":v;grid.append(d)});
el("choice").textContent="Zero chooses column "+c.move;
el("values").textContent="Column 2   "+c.scores[1].toFixed(4)+"    /    Column 4   "+c.scores[3].toFixed(4);
el("note").textContent=reply===4?(model==="Sequence"?"Zero won on the recorded defence. The alternative below defeats this same player.":"Choosing column 2 gives up the forced win on this test."):"On this reply all four variants choose the same next move.";
el("line").replaceChildren();c.line.forEach((n,i)=>{const a=document.createElement("span");a.className=i%2?"other":"key";a.textContent=n;el("line").append(a," ")});
}
render()
</script></html>"""
(OUT/"case.html").write_text(page.replace("DATA",json.dumps(cases)))

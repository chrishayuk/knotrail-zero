"""Export the three emergent guarantees and a causal term intervention."""
from pathlib import Path
import json
import sqlite3
import sys

out=Path(sys.argv[1]) if len(sys.argv)>1 else Path("results/capability")
db=sqlite3.connect((out/"capabilities.sqlite").resolve().as_uri()+"?mode=ro",uri=True)


def policy(text):
    terms=[]
    for row in text.splitlines():
        _,w,birth,*tests=row.split()
        terms.append([float(w),[list(map(int,c.split(","))) for c in tests]])
    return terms


def board(a,b):
    return [2 if a&(1<<(8*j+i)) else 4 if b&(1<<(8*j+i)) else 1 for j in range(6) for i in range(7)]


cases=[]
for s in (101,102,103):
    head,body=(out/f"players/{s}.zero").read_text().split("\n",1)
    k=int(head.split()[1])
    early,late=map(policy,body.split("late\n"))
    name,=db.execute("SELECT early FROM publication WHERE seed=? AND step=500 AND gate='route'",(s,)).fetchone()
    assert name in ("sleep","start")
    diff=db.execute("""SELECT panel,position FROM verified WHERE panel IN ('A','B') AND seed=? AND step=500 AND method='route'
        EXCEPT SELECT panel,position FROM verified WHERE seed=? AND method='reference' AND step=100""",(s,s)).fetchall()
    assert len(diff)==1
    panel,pos=diff[0]
    root=db.execute("SELECT mine,theirs FROM exam WHERE panel=? AND position=?",(panel,pos)).fetchone()
    stages={"sleep":500 if name=="sleep" else 0,"reference":100,"route":500}
    checks={}
    with (out/"proof.txt").open() as f:
        next(f)
        for row in f:
            who,g,m,p,i,z,n,line=row.split()
            if (int(who),p,int(i))==(s,panel,pos) and stages.get(m)==int(g):
                checks[m]=[int(n),"" if z=="W" else line]
    assert checks["sleep"][1] and checks["reference"][1] and not checks["route"][1]
    cases.append(dict(label=f"Seed {s} · {panel}{pos}",root=board(*root),split=k,early=early,late=late,
                      checks=[checks[x] for x in ("sleep","reference","route")]))
terms=[[w,[list(map(int,a.split(","))) for a in cells.split("/")]]
       for w,cells in db.execute("SELECT after,template FROM term WHERE seed=101 ORDER BY term_no")]
interventions=[]
for i,a,b,x,y in db.execute("""SELECT group_no,mine,theirs,before,after
      FROM intervention JOIN capability USING(seed,group_no)
      WHERE seed=101 AND operation='zero' AND term_no=176 ORDER BY group_no"""):
    interventions.append(dict(label=f"Strategy {i} · "+("lost" if y=="F" else "restored"),root=board(a,b),won=x=="W"))
assert len(interventions)==21
destination=Path(sys.argv[2]) if len(sys.argv)>2 else out
selector=None
if destination!=out:
    header,body=(destination/"players/101-100-term.zero").read_text().split("\n",1)
    assert body.endswith("alt 176 1 0.0\n")
    assert policy(body.split("alt ")[0])==terms
    tokens=iter(header.split()[1:])
    def branch():
        v=next(tokens)
        if v.startswith("l"):
            return int(v[1:])
        assert v.startswith("t")
        return [int(v[1:]),branch(),branch()]
    selector=branch()
    assert next(tokens,None) is None
    for row in (destination/"term.txt").read_text().splitlines()[1:]:
        i,a,b,on,off,context,leave,n,witness=row.split()
        if on!=off:
            item=next(case for case in interventions if case['root']==board(int(a),int(b)))
            item.update(context=context=="W",held=leave=="W",calls=int(n))
page=r'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Knotrail Zero · Strategy laboratory</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;padding:28px 16px;max-width:950px;color:#e6efec;background:#0b2129;font:16px/1.5 system-ui}
h1{font-size:clamp(25px,4vw,39px);line-height:1.1;margin:10px 0}small{letter-spacing:2px;color:#90d4c8}
main{display:grid;grid-template-columns:1.25fr 1fr;gap:28px;margin-top:22px}
button,select{border-radius:8px;border:1px solid #7191a1;background:#143642;color:inherit;padding:9px;font:inherit;cursor:pointer}
button:enabled:hover,button[aria-pressed=true]{background:#93dfcf;color:#122e32}button:disabled{opacity:.38;cursor:default}
#board,#choices{display:grid;grid-template-columns:repeat(7,1fr);gap:5px;background:#244b59;padding:10px;border-radius:10px}
#choices{margin-top:6px;padding:5px;background:none}#choices button{padding:8px 0}i{aspect-ratio:1;border-radius:100%;background:#0d2126}
i.a2{background:#ffc658}i.a4{background:#75ceff}i.last{box-shadow:inset 0 0 0 4px white}
#proof{color:#98e8d7;font-weight:600;font-size:20px;margin-top:14px}#turn{min-height:48px}#line{word-break:break-all;font:18px monospace;letter-spacing:2px}
p{margin:12px 0}nav{display:flex;gap:6px;flex-wrap:wrap}footer{color:#abc6c6;font-size:14px;border-top:1px solid #476469;margin-top:22px;padding-top:12px}
@media(max-width:700px){main{display:block}body{padding-top:14px}aside{margin-top:18px}}
</style>
<small>KNOTRAIL ZERO &nbsp; / &nbsp; STRATEGY LABORATORY</small>
<h1 id="title"></h1>
<nav><button id="handoff">Policy handoff</button><button id="ablation">Term intervention</button><select id="cases" aria-label="Choose a position"></select></nav>
<p id="intro"></p>
<main><section><div id="board"></div><div id="choices"></div>
<p><b style="color:#ffc658">● Zero</b> &nbsp; <b style="color:#75ceff">● Defence</b> &nbsp; White ring marks the last move.</p></section>
<aside><nav id="tabs"></nav><div id="proof"></div><p id="detail"></p><p id="turn"></p><p id="line"></p>
<button id="next">Next move</button> <button id="back">Back</button> <button id="reset">Reset</button>
<p>Follow a refutation with Next move or pick a column when defending. If the win is guaranteed, try any available defence.</p>
</aside></main>
<footer>The direct player evaluates only the current board. A separate verifier runs locally, trying every legal defence until it finds a draw or loss, or proves victory. The first experiment uses examination boards. The intervention uses self-play positions from the step-100 joint fit.</footer>
<script>
const [cases,terms,changes,selector]=FROZEN;
BOARD_JS
const ablated=terms.map((t,i)=>i===176?[0,t[1]]:t);
const $=id=>document.getElementById(id);
let mode=0,idx=0,k=0,path="",proof,record;
function ply(b){return b.filter(x=>x!==1).length}
function early(b){return k===0||(k>=2&&ply(b)<[0,0,record.split,21,24][k])}
function disabled(b,trace=[]){
 if(k!==2)return k===1;
 let node=selector;
 while(Array.isArray(node)){
  const [id,yes,no]=node;
  const active=moves(b).some(x=>{
   const y=Math.floor(landing(b,x)/7);
   return terms[id][1].every(([dy,dx,mask])=>{
    const a=x+dx,h=y+dy;
    return (a<0||a>=7||h<0||h>=6?8:b[7*h+a])&mask
   })
  });
  trace.push(id+(active?" active":" inactive"));
  node=active?yes:no
 }
 return node===1
}
function pick(b){return choose(b,mode?(disabled(b)?ablated:terms):(early(b)?record.early:record.late))}
function verify(){
 let count=0;
 function dfs(b,path){
  count++;const m=pick(b),[q,w]=play(b,m,2),p=path+(m+1);
  if(w)return w===2?"":p;
  for(const x of moves(q)){
   const [t,z]=play(q,x,4),l=p+(x+1),fail=z?l:dfs(t,l);
   if(fail)return fail
  }
  return ""
 }
 const fail=dfs(record.root,"");
 if(!mode&&k<3&&(record.checks[k][1]!==fail||record.checks[k][0]!==count))throw Error("Proof ledger mismatch");
 if(mode&&k===2&&(record.context!==!fail||count!==record.calls))throw Error("Context proof mismatch");
 if(mode&&k<2&&(!fail)!==(k===0?record.won:!record.won))throw Error("Intervention mismatch");
 return {fail,count}
}
function start(stage){
 k=stage;path="";record=(mode?changes:cases)[idx];proof=verify();
 $("tabs").replaceChildren();
 const tabs=mode?["Intact","Term removed"]:["Early only","Reference only","Combined"];
 if(selector)tabs.push(...(mode?["Learned activation"]:["Fixed 21","Fixed 24"]));
 tabs.forEach((label,i)=>{
  const b=document.createElement("button");b.textContent=label;b.setAttribute("aria-pressed",i===k);b.onclick=()=>start(i);$("tabs").append(b)
 });
 $("proof").textContent=(proof.fail?"Refuted":"Guaranteed win")+" · "+proof.count.toLocaleString()+" calls";
 $("detail").textContent=mode?("Term 176 weight is "+(k?"zero.":"1.851.")):"The combined policy switches to the reference from ply "+record.split+". This board begins at ply "+ply(record.root)+".";
 if(mode&&k===2)$("detail").textContent="The learned rule uses five template tests. When this strategy was omitted from the fit, the resulting player "+(record.held?"still won.":"could be defeated.");
 if(!mode&&k>=3)$("detail").textContent="Switch at "+(k===3?"21 stones, fixed in advance.":"24 stones, identified after examining all ten thresholds.");
 render()
}
function select(m){
 mode=m;idx=0;
 $("title").textContent=m?"One computation, opposite effects":"A win neither policy can secure alone";
 $("intro").textContent=m?"On seed 101, removing a single term broke 18 guarantees and restored three. Inspect the same board with and without it.":"Each policy can be defeated on these three boards. Switching between them at the learned point covers every legal defence.";
 if(selector&&m)$("intro").textContent="Try the learned switch on each of the 21 training strategies. It can turn term 176 on or off at every decision. On a separate trial, fitting without the selected strategy succeeded on 16 of 21.";
 $("cases").innerHTML=(m?changes:cases).map((c,i)=>'<option value="'+i+'">'+c.label+'</option>').join("");
 $("handoff").setAttribute("aria-pressed",!m);$("ablation").setAttribute("aria-pressed",!!m);start(m?0:2)
}
function render(){
 let b=record.root,w=0,i=-1;
 for(let n=0;n<path.length;n++) [b,w,i]=play(b,+path[n]-1,n%2?4:2);
 const defence=path.length%2===1,follow=proof.fail.startsWith(path)&&path.length<proof.fail.length;
 const m=w?-1:defence?(follow?+proof.fail[path.length]-1:-1):pick(b);
 $("board").innerHTML=Array.from({length:42},(_,j)=>{const z=35-7*Math.floor(j/7)+j%7;return '<i class="a'+b[z]+(z===i?' last':'')+'"></i>'}).join("");
 $("choices").replaceChildren();
 for(let x=0;x<7;x++){const btn=document.createElement("button");btn.textContent=x+1;btn.disabled=!!w||!defence||landing(b,x)<0;
 btn.onclick=()=>{path+=x+1;render()};$("choices").append(btn)}
 if(mode&&k===2&&!w&&!defence){
  const trace=[],off=disabled(b,trace);
  $("detail").textContent=trace.join(" → ")+" → 176 "+(off?"off.":"on.")+" With this strategy omitted from fitting, the player "+(record.held?"still won.":"could be defeated.");
 }
 const who=mode?"Zero":early(b)?"Early policy":"Reference";
 $("turn").textContent=w?({1:"Draw",2:"Zero wins",4:"The defence wins."})[w]:defence?(m<0?"Pick a reply.":"The recorded defence plays "+(m+1)+"."):"Ply "+ply(b)+" · "+who+" chooses "+(m+1)+".";
 $("line").textContent=path||"—";$("next").disabled=m<0;$("back").disabled=!path;
 $("next").onclick=()=>{path+=m+1;render()}
}
$("handoff").onclick=()=>select(0);$("ablation").onclick=()=>select(1);
$("cases").onchange=e=>{idx=+e.target.value;start(mode?0:2)};$("reset").onclick=()=>start(k);$("back").onclick=()=>{path=path.slice(0,-1);render()};select(0);
</script></html>'''
code=Path(__file__).with_name("direct-board.js").read_text()
(destination/"case.html").write_text(page.replace("FROZEN",json.dumps([cases,terms,interventions,selector],separators=(",",":"))).replace("BOARD_JS",code))

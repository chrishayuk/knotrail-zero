"""A standalone defence explorer. The browser recomputes the proof from the policies."""
import json
from pathlib import Path
import sys

out=Path(sys.argv[1]) if len(sys.argv)>1 else Path("results/consolidate")
work=Path(sys.argv[2]) if len(sys.argv)>2 else Path("work/consolidate")
cases=[]
for seed,index in [(3,240),(3,176),(2,125)]:
    records=[s.split() for s in (out/"transfer-proof.txt").read_text().splitlines()[1:]]
    selected={r[1]:r for r in records if int(r[0])==seed and int(r[2])==index}
    x,y=map(int,selected['pre'][3:5])
    board=[2 if x&(1<<(8*j+i)) else 4 if y&(1<<(8*j+i)) else 1 for j in range(6) for i in range(7)]
    assert [selected[k][5] for k in ('pre','slow','divergence')]==['W','F','W']
    cases.append(dict(seed=seed,index=index,board=board,line=selected['slow'][-1],
                      calls=[int(selected[k][6]) for k in ('pre','slow','divergence')]))

def policy(s,k):
    result=[]
    for row in (work/f"S4-{s}-100/100-{k}.model").read_text().splitlines():
        if row.startswith('move-term '):
            _,weight,born,*cells=row.split()
            result.append([float(weight),[list(map(int,c.split(','))) for c in cells]])
    assert result
    return result

policies={s:[policy(s,k) for k in ('pre','slow','divergence')] for s in (2,3)}
page=r'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Zero during sleep · Defence explorer</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;padding:32px 16px;max-width:900px;color:#eaf0ee;background:#10252a;font:16px/1.5 system-ui}
h1{font-size:clamp(26px,4vw,40px);line-height:1.1;margin:8px 0 16px}small{letter-spacing:2px;color:#90d4c8}
main{display:grid;grid-template-columns:1.45fr 1fr;gap:26px;margin-top:20px}
button,select{border-radius:8px;border:1px solid #739594;background:#17373e;color:inherit;padding:10px;font:inherit;cursor:pointer}
button:hover,button[aria-pressed=true]{background:#93dfcf;color:#122e32}button:disabled{opacity:.4;cursor:default}
#board,#choices{display:grid;grid-template-columns:repeat(7,1fr);gap:5px;background:#234950;padding:10px;border-radius:10px}
#choices{margin-top:6px;padding:5px;background:none}#choices button{padding:8px 0}i{aspect-ratio:1;border-radius:100%;background:#0d2126}
i.a2{background:#ffc658}i.a4{background:#75ceff}i.last{box-shadow:inset 0 0 0 4px white}
#proof{color:#98e8d7;font-weight:600}#turn{min-height:48px}#line{word-break:break-all;font:20px monospace;letter-spacing:3px}
p{margin:12px 0}footer{color:#abc6c6;font-size:14px;border-top:1px solid #476469;margin-top:24px;padding-top:12px}
@media(max-width:700px){main{display:block}body{padding-top:16px}aside{margin-top:18px}}
</style>
<small>KNOTRAIL ZERO &nbsp; / &nbsp; CONNECT FOUR</small>
<h1>The win Zero lost during sleep</h1>
<p>Three positions from a fresh test of 300. Zero could beat every defence before sleep. After replay it could be defeated. A separate private repair reinstated each win.</p>
<select id="case" aria-label="Select a position"></select>
<main><section><div id="board" aria-label="Connect Four board"></div><div id="choices"></div>
<p><b style="color:#ffc658">● Zero</b> &nbsp; <b style="color:#75ceff">● You</b> &nbsp; White ring marks the last move.</p></section>
<aside>
<div id="tabs"><button>Before</button> <button>After sleep</button> <button>Repaired</button></div>
<p id="proof"></p><p id="turn"></p><p id="line"></p>
<button id="step">Next move</button> <button id="back">Back</button> <button id="reset">Reset</button>
<p>Use Next move to follow the recorded defence while it applies. On your turn you can also pick any available column under the board. Changing player restarts the position.</p>
</aside></main>
<footer>Five-generation schedule, step 100. The direct policy scores moves without search. The verifier separately tries every legal reply until it finds a refutation or proves the win. These cases illustrate recoveries selected after evaluation. The repair also lost two guarantees across 900 seed and position pairs.</footer>
<script>
const cases=CASEDATA, policies=POLICYDATA;
BOARD_CODE
function check(c,stage){
 let count=0;
 function visit(b,path){
  count++;
  const m=choose(b,policies[c.seed][stage]),[q,w]=play(b,m,2),p=path+(m+1);
  if(w)return w===2?"":p;
  for(const x of moves(q)){
   const [t,z]=play(q,x,4),line=p+(x+1),fail=z?line:visit(t,line);
   if(fail)return fail
  }
  return ""
 }
 const witness=visit(c.board,"");
 if(count!==c.calls[stage]||witness!==(stage===1?c.line:""))throw Error("Frozen policy differs from the Rust ledger");
 return witness
}
const $=id=>document.getElementById(id);
let idx=0, stage=1, path="";
const tabs=[...$("tabs").children];
function restart(k){stage=k;path="";const c=cases[idx],fail=check(c,k);
 $("proof").textContent=(fail?"Refuted":"Guaranteed win")+" · "+c.calls[k]+" policy calls";
 tabs.forEach((b,i)=>b.setAttribute("aria-pressed",i===k));render()}
function render(){
 const c=cases[idx];let b=c.board,w=0,i=-1;
 for(let n=0;n<path.length;n++) [b,w,i]=play(b,+path[n]-1,n%2?4:2);
 const your=path.length%2===1;
 const m=w?-1:your?(c.line.startsWith(path)&&path.length<c.line.length?+c.line[path.length]-1:-1):choose(b,policies[c.seed][stage]);
 $("board").innerHTML=Array.from({length:42},(_,j)=>{const z=35-7*Math.floor(j/7)+j%7;return '<i class="a'+b[z]+(z===i?' last':'')+'"></i>'}).join("");
 $("choices").replaceChildren();
 for(let x=0;x<7;x++){const btn=document.createElement("button");btn.textContent=x+1;btn.disabled=!!w||!your||landing(b,x)<0;
 btn.onclick=()=>{path+=x+1;render()};$("choices").append(btn)}
 $("turn").textContent=w?({1:"Draw",2:"Zero wins",4:"You win. This defence refutes the policy."})[w]:
 your?(m<0?"Your turn. Pick a column.":"Your turn. The recorded defence plays "+(m+1)+"."):"Zero chooses column "+(m+1)+".";
 $("line").textContent=path||"—";$("back").disabled=!path;$("step").disabled=m<0;
 $("step").onclick=()=>{path+=m+1;render()}
}
$("case").innerHTML=cases.map((c,i)=>'<option value="'+i+'">Seed '+c.seed+' · Position '+c.index+'</option>').join("");
$("case").onchange=e=>{idx=+e.target.value;restart(stage)};
tabs.forEach((b,i)=>b.onclick=()=>restart(i));$("reset").onclick=()=>restart(stage);$("back").onclick=()=>{path=path.slice(0,-1);render()};restart(1);
</script></html>'''
(out/'case.html').write_text(page.replace('BOARD_CODE',Path(__file__).with_name('direct-board.js').read_text().rstrip()).replace('CASEDATA',json.dumps(cases)).replace('POLICYDATA',json.dumps(policies,separators=(',',':'))))

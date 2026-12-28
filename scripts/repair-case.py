"""Reproduce an old-policy intervention and contrast it with actual refitting."""
from pathlib import Path
import json
import sys

out=Path(sys.argv[1]) if len(sys.argv)>1 else Path("results/repair")
work=Path(sys.argv[2]) if len(sys.argv)>2 else Path("work/repair")
a,b,_,size,_,_,patch=(out/"branches-101.txt").read_text().splitlines()[1].split()
assert size=="2"
assert (out/"diagnostic-101.txt").read_text().splitlines()[1].split()[:4]==[a,b,"0","1"]


def board(x,y):
    return [2 if int(x)&(1<<(8*j+i)) else 4 if int(y)&(1<<(8*j+i)) else 1
            for j in range(6) for i in range(7)]


def terms(name):
    result=[]
    for row in (work/"R-101-500"/(name+".model")).read_text().splitlines():
        if row.startswith("move-term "):
            _,weight,born,*tests=row.split()
            result.append([float(weight),[list(map(int,t.split(","))) for t in tests]])
    return result


data=dict(root=board(a,b),patch=[board(*s.split(",")) for s in patch.split("/")],
          terms=[terms(name) for name in ("0-slow","100-slow","100-branches")])
assert data["root"]==data["patch"][0]
assert all(x[1]==y[1] for x,y in zip(data["terms"][1],data["terms"][2],strict=True))
page=r'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>One win, two repairs · Knotrail Zero</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:940px;background:#10232c;color:#e3f0f1;padding:32px 18px;font:16px/1.5 system-ui}
h1{margin:6px 0;font-size:clamp(28px,5vw,44px);line-height:1.1}small{color:#82d8ca;letter-spacing:2px}
p{margin:12px 0}main{display:grid;grid-template-columns:1.25fr 1fr;gap:26px;margin:24px 0}
button{font:inherit;color:inherit;background:#193744;border:1px solid #7097a2;padding:8px 11px;border-radius:7px;cursor:pointer}
button:disabled{opacity:.38;cursor:default}button:enabled:hover,button[aria-pressed=true]{background:#a8eadb;color:#0f2a30}
nav{display:flex;gap:6px;flex-wrap:wrap}#board,#choices{display:grid;grid-template-columns:repeat(7,1fr);gap:6px;padding:10px}
#board{background:#255164;border-radius:14px}#choices button{padding:6px 0}i{background:#10232c;aspect-ratio:1;border-radius:100%}
.a2{background:#ffd070}.a4{background:#74c4ff}.last{box-shadow:inset 0 0 0 4px white}
#proof{font-size:21px;color:#96ebd7;font-weight:700}#line{font:18px monospace;letter-spacing:2px}
#changes,footer{border-top:1px solid #41616c;padding-top:14px}footer{color:#bcd4da;font-size:14px}
@media(max-width:720px){main{display:block}body{padding-top:20px}}
</style>
<small>KNOTRAIL ZERO &nbsp; / &nbsp; SEED 101 &nbsp; / &nbsp; STEP 100</small>
<h1>One win, two repairs</h1>
<p>Zero originally won against every defence here. Its later policy loses to 6, 6, 6, 5. The first 6 still leaves a forced win. Zero gives it up on its second turn.</p>
<nav id="tabs"><button>Historical</button><button>Later</button><button>A only</button><button>B only</button><button>A + B</button><button>Learned repair</button></nav>
<main><section><div id="board"></div><div id="choices"></div>
<b style="color:#ffd070">● Zero</b> &nbsp; <b style="color:#74c4ff">● Defence</b> &nbsp; White ring marks the last move.</section>
<section><div id="proof"></div><p id="detail"></p><p id="turn"></p><p id="line"></p>
<button id="next">Next move</button> <button id="back">Back</button> <button id="reset">Reset</button>
<p>Step through the refutation or choose a defence under the board. For a guaranteed win, pick any legal reply.</p>
<p id="changes"></p></section></main>
<footer>This is a selected historical training example. A and B are exact interventions on two boards, chosen by rerunning the verifier after every change. Learned repair uses the refitted direct policy with no overrides. All moves and proofs run locally from the frozen policies. The solver diagnosis is shown only in the introduction.</footer>
<script>
const data=FROZEN;
BOARD_CODE
function policy(b,k){
 if(k===0)return 0;
 if(k===5)return 2;
 for(let i=0;i<2;i++)if((k===i+2||k===4)&&data.patch[i].every((x,j)=>b[j]===x))return 0;
 return 1
}
function move(b,k){return choose(b,data.terms[policy(b,k)])}
function verify(k){
 let count=0;
 function dfs(b,path){
  count++;const m=move(b,k),[q,w]=play(b,m,2),p=path+(m+1);
  if(w)return w===2?"":p;
  for(const x of moves(q)){
   const [t,z]=play(q,x,4),l=p+(x+1),fail=z?l:dfs(t,l);
   if(fail)return fail
  }
  return ""
 }
 const fail=dfs(data.root,"");
 if(fail!==["","6665","776661611175","6665","",""][k])throw Error("Unexpected outcome");
 return {fail,count}
}
function change(b){
 const old=data.terms[1],next=data.terms[2],a=choose(b,old),z=choose(b,next);
 if(a===z)return "Both the later and refitted players choose column "+(a+1)+" on this board.";
 function active(cells,x){
  const y=Math.floor(landing(b,x)/7);
  return +cells.every(([dy,dx,mask])=>{
   const i=x+dx,j=y+dy;
   return mask & (i<0||i>6||j<0||j>5?8:b[7*j+i])
  })
 }
 let largest=-Infinity,id=0,prior=0,after=0;
 old.forEach(([w,cells],i)=>{
  const diff=active(cells,z)-active(cells,a),n=next[i][0];
  prior+=w*diff;after+=n*diff;
  if((n-w)*diff>largest){largest=(n-w)*diff;id=i}
 });
 return "Column "+(z+1)+" versus "+(a+1)+". The learned score margin moves from "+prior.toFixed(3)+" to "+after.toFixed(3)+". The largest individual push comes from policy term "+(id+1)+" (weight "+old[id][0].toFixed(3)+" → "+next[id][0].toFixed(3)+")."
}
const descriptions=["The historical direct player covers all legal replies.","The later player can be defeated in four plies.","Restore the old move at the root. A different line now defeats Zero.","Restore only the later decision on the alternative line. The original defence still works.","Restore both moves. No refutation remains.","Refit on 320 searches across historical failures. This player wins here without either override."];
const $=s=>document.getElementById(s),tabs=[...$("tabs").children];
let stage=1,path="",proof;
function restart(k){
 stage=k;path="";proof=verify(k);
 tabs.forEach((t,i)=>t.setAttribute("aria-pressed",i===k));
 $("proof").textContent=(proof.fail?"Refuted":"Guaranteed win")+" · "+proof.count+" calls";
 $("detail").textContent=descriptions[k];render()
}
function render(){
 let b=data.root,w=0,i=-1;
 for(let j=0;j<path.length;j++) [b,w,i]=play(b,+path[j]-1,j%2?4:2);
 const defence=path.length%2===1,follow=proof.fail.startsWith(path)&&path.length<proof.fail.length;
 const m=w?-1:defence?(follow?+proof.fail[path.length]-1:-1):move(b,stage);
 $("board").innerHTML=Array.from({length:42},(_,j)=>{const z=35-7*Math.floor(j/7)+j%7;return '<i class="a'+b[z]+(z===i?' last':'')+'"></i>'}).join("");
 $("choices").replaceChildren();
 for(let x=0;x<7;x++){const btn=document.createElement("button");btn.textContent=x+1;btn.disabled=!!w||!defence||landing(b,x)<0;
 btn.onclick=()=>{path+=x+1;render()};$("choices").append(btn)}
 $("turn").textContent=w?({1:"Draw",2:"Zero wins",4:"The defence wins."})[w]:defence?(m<0?"Pick a reply.":"The recorded defence plays "+(m+1)+"."):"Zero chooses column "+(m+1)+".";
 $("line").textContent=path||"—";$("next").disabled=m<0;$("back").disabled=!path;
 $("next").onclick=()=>{path+=m+1;render()};
 $("changes").textContent=w||defence?"":change(b)
}
tabs.forEach((t,i)=>t.onclick=()=>restart(i));$("back").onclick=()=>{path=path.slice(0,-1);render()};$("reset").onclick=()=>restart(stage);restart(1);
</script></html>'''
code=Path(__file__).with_name("direct-board.js").read_text()
(out/"case.html").write_text(page.replace("FROZEN",json.dumps(data,separators=(",",":"))).replace("BOARD_CODE",code))

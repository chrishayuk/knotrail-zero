"""Package the verified subset without fetching any external assets."""

from witness import examples
from pathlib import Path
import json

template = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>The win that was already there · Zero</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#111b23;color:#f4f0de;font:18px/1.5 system-ui,sans-serif}
main{max-width:1120px;width:92%;margin:auto;padding:3vh 0}header,nav,footer{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
header,footer{color:#add5d1;font:600 13px/1.6 ui-monospace,monospace;letter-spacing:.1em}
h1{font-size:clamp(32px,4vw,60px);letter-spacing:-.05em;line-height:1.04;margin:22px 0 26px}
article{display:grid;grid-template-columns:1.1fr 1fr;align-items:center;gap:6%}
#board{display:grid;grid-template-columns:repeat(7,1fr);text-align:center;gap:7px;padding:18px;background:#203947;border-radius:18px;color:#afc8cd}
i{display:block;min-width:0;aspect-ratio:1;border-radius:50%;background:#111b23}i.x{background:#ffbd55}i.o{background:#64b9c0}
i.mark{box-shadow:inset 0 0 0 5px #fff}i.route{outline:2px solid #ffbd55;outline-offset:2px}
button,select{background:transparent;color:inherit;border:1px solid #69818c;border-radius:9px;font:inherit;font-size:15px;padding:11px;cursor:pointer}
button[aria-pressed=true]{background:#ffbd55;color:#111b23;border-color:#ffbd55}
button:hover,select:hover{border-color:#fff}nav{justify-content:flex-start;gap:6px}
h2{font-size:clamp(24px,2.5vw,36px);letter-spacing:-.03em;margin:20px 0 0}
p{color:#c0ccd1;margin:12px 0 24px}small{display:block;color:#9dbecc;margin:14px 0}footer{margin-top:26px;border-top:1px solid #425662;padding-top:16px;letter-spacing:0}
@media(max-width:850px){article{display:block}#board{padding:10px;gap:5px}main{max-width:560px;padding:22px 0}h1{margin:20px 0}nav{margin-top:18px}button{font-size:14px;padding:9px}body{font-size:16px}}
</style>
<main><header><span>KNOTRAIL ZERO / INVENT</span><select aria-label="Recovered position" id="which"></select></header>
<h1>The win that was already there</h1>
<article><section><div id="board" role="img"></div><small>Amber to play · White ring marks the recorded move</small></section>
<section><nav><button>Position</button><button>Before</button><button>After</button><button>Direct A</button></nav>
<div aria-live="polite"><h2 id="headline"></h2><p id="detail"></p></div>
<p>One frozen Connect Four fit went from 173 to 212 guaranteed wins on 256 fresh endgames. All 39 recoveries were immediate wins that Direct A already knew. Twelve new fits recovered none through exhaustive editing.</p>
<small>Selected examples from a separate replication. Each position starts with six empty squares. Outcomes come from verified reply trees.</small>
</section></article>
<footer><span>← → step · ↑ ↓ position · R reset</span><span id="status"></span></footer></main>
<script>
const data=CASES, el=id=>document.getElementById(id), select=el("which"), buttons=[...document.querySelectorAll("button")];
let step=0;
data.forEach((r,i)=>select.add(new Option("Board "+r.index+" · "+(i+1)+" / "+data.length,i)));
function render(n){
 step=Math.min(3,Math.max(0,n));let r=data[select.selectedIndex], move=step===1?r.old:r.new, grid=Array.from({length:7},()=>[]);
 r.root.forEach((x,j)=>grid[x].push(j%2?"o":"x"));const y=grid[move].length,route=new Set();
 if(step)grid[move].push("x");
 if(step>1)for(let [dx,dy] of [[1,0],[0,1],[1,1],[1,-1]])for(let a=-3;a<=0;a++){
 let seq=[0,1,2,3].map(i=>[move+(i+a)*dx,y+(i+a)*dy]);
 if(seq.every(([c,j])=>grid[c]?.[j]==="x"))seq.forEach(([c,j])=>route.add(7*j+c))}
 let b=el("board");b.replaceChildren();
 for(let x=1;x<=7;x++){let label=document.createElement("span");label.textContent=x;b.append(label)}
 for(let j=5;j>=0;j--)for(let c=0;c<7;c++){let t=document.createElement("i");t.className=(grid[c][j]||"")+(step&&c===move&&j===y?" mark":"")+(route.has(7*j+c)?" route":"");b.append(t)}
 const col=move+1;
 el("headline").textContent=["Can you spot the win?","Column "+col+" gives it away","Column "+col+" wins immediately","Direct A chose column "+col][step];
 el("detail").textContent=["Two earlier players disagree. A learned rule gives one of them the final say. Pick a column in your head before revealing the move.","The guard is false. The original fallback gives B the move because its disc lands above row four. An opponent can prevent a win.","The edit swaps the two branches. The new fallback picks A after move seven. With six spaces left the guard cannot fire.","Direct A makes the same move. The edit stopped an override. It restored a winning decision the player already had."][step];
 b.setAttribute("aria-label",el("headline").textContent+" · columns from bottom, X amber, O teal. "+grid.map(x=>x.join("").toUpperCase()).join(", "));
 buttons.forEach((btn,j)=>btn.setAttribute("aria-pressed",step===j));el("status").textContent="STEP "+(step+1)+" / 4";
}
buttons.forEach((b,j)=>b.onclick=()=>render(j));select.onchange=()=>render(0);
document.onkeydown=e=>{if(e.target===select||e.ctrlKey||e.metaKey||e.altKey)return;
if(e.key==="ArrowRight")render(step+1);else if(e.key==="ArrowLeft")render(step-1);
else if(e.key.toLowerCase()==="r"){select.selectedIndex=0;render(0)}
else if(["ArrowDown","ArrowUp"].includes(e.key)){select.selectedIndex=(select.selectedIndex+(e.key==="ArrowDown"?1:-1)+data.length)%data.length;render(0)}
else return;e.preventDefault()};
render(0);
</script></html>"""
if __name__ == "__main__":
    Path(__file__).with_name("Recovery.html").write_text(
        template.replace("CASES", json.dumps(examples(), separators=(",", ":")))
    )

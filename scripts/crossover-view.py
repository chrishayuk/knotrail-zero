"""A local viewer for the exact outcomes at every step of the direct ARENA exhibition."""

from pathlib import Path
import json

root = Path("results/crossover")
row = next(
    r.split()
    for r in (root / "reference-games.txt").read_text().splitlines()
    if r.startswith("ARENA 0 guided 100 ")
)
states = {}
for r in (root / "played.txt").read_text().splitlines()[1:]:
    s, v, g, d, a = r.split()
    states[s] = [v, int(g), int(d), int(a)]
data = json.dumps([row[8:], row[7], states], separators=(",", ":"))
page = """<!doctype html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>Where the win slipped away · Knotrail Zero</title>
<style>
:root{color-scheme:dark;font:16px system-ui;color:#eaf0fa;background:#10141c}
body{margin:3vw auto;max-width:1000px;padding:1.5rem}
h1{font-size:clamp(28px,5vw,47px);line-height:1.05;letter-spacing:-1.5px;margin:.35em 0}
b,small{color:#9fb5ca;letter-spacing:1px}p{color:#aabaD0;line-height:1.5}
nav{display:flex;gap:.5rem;flex-wrap:wrap;align-items:center}select,button{font:inherit;color:inherit;background:#253044;border:0;border-radius:.45em;padding:.55em .8em;max-width:100%}
button:disabled{opacity:.4}button:not(:disabled),select{cursor:pointer}
main{display:grid;grid-template-columns:1.2fr 1fr;gap:2rem;align-items:center;margin-top:2rem}
section{min-width:0}#board,#values{display:grid;grid-template-columns:repeat(7,1fr);gap:2%;padding:3%;border-radius:1rem;text-align:center;font-size:clamp(10px,2vw,15px)}
#board{background:#24375b;aspect-ratio:7/6;grid-template-rows:repeat(6,1fr)}
i{background:#10141c;border-radius:50%}.a{background:#ffbf54}.g{background:#5ddadc}
#values div{padding:.35em 0;border-bottom:3px solid transparent}#values .picked{border-color:white}
.W{color:#6fe2bd}.L{color:#ff9388}.D{color:#b2c0d5}#bar{width:100%;accent-color:#76dedb}
h2{font-size:1.5rem}article{display:flex;justify-content:space-between;gap:.4em;padding:.85rem 0;border-bottom:1px solid #273246}
#marks{display:flex;gap:.35rem;flex-wrap:wrap;margin-top:.7em}#marks button{font-size:14px}
#marks .active{outline:2px solid white}footer{font-size:.9rem;color:#afbdd1;line-height:1.6;margin-top:1.6rem}
@media(max-width:700px){main{grid-template-columns:1fr;gap:.25rem}body{padding:.8rem}}
</style>
<b>KNOTRAIL ZERO &nbsp; / &nbsp; MATCH REVIEW</b>
<h1>Where the win slipped away</h1>
<p>Explore 256 games between Zero Guided at 100 simulations and ARENA Direct. Each label shows what perfect play can achieve for the player about to move.</p>
<nav><select id="game" aria-label="Game"></select><button id="prev">← Back</button><button id="next">Next →</button><button id="jump">Next mistake</button></nav>
<main><section>
<div id="board" role="img" aria-label="Connect Four board"></div><div id="values"></div>
<input type=range min=6 id="bar" aria-label="Stones on the board">
<nav><span style="color:#5ddadc">● Guided</span> &nbsp; <span style="color:#ffbf54">● ARENA</span></nav>
</section><section><small id="turn"></small><h2 id="title"></h2><p id="description"></p>
<div id="picks"></div>
<p>Jump to a move that lowered the achievable outcome</p><div id="marks"></div></section></main>
<footer>The underlined column was played. Other suggestions are frozen players responding to the very same board. A winning move still requires correct continuation. Each opening appears twice with colours reversed. The independent Pascal Pons solver scored positions only after play.</footer>
<script>
const [games,scores,states]=DATASET;
const $=s=>document.getElementById(s), names={W:"Win",D:"Draw",L:"Loss",X:"Full"};
let i=0,t=6,errors=[];
const who=(i,p)=>(i+p)%2?"Guided":"ARENA";
function best(v){return v.includes("W")?"W":v.includes("D")?"D":"L"}
function mistakes(j){let l=games[j],out=[];for(let p=6;p<l.length;p++){let v=states[l.slice(0,p)][0];if(best(v)!=v[l[p]])out.push(p)}return out}
function show(){
 const line=games[i],s=line.slice(0,t),[v,g,d,a]=states[s],col=+line[t],actor=who(i,t);
 const slots=Array.from({length:7},()=>[]);
 [...s].forEach((c,p)=>slots[c].push((p+i)%2?"g":"a"));
 $("board").innerHTML=Array.from({length:42},(_,j)=>'<i class="'+(slots[j%7][5-Math.floor(j/7)]||'')+'"></i>').join('');
 $("values").innerHTML=[...v].map((k,c)=>'<div class="'+k+(col==c?' picked':'')+'">'+(c+1)+'<br>'+names[k]+'</div>').join('');
 $("title").textContent=actor+' plays column '+(col+1);
 $("turn").textContent=t+' STONES · MOVE '+(t+1)+' OF '+line.length;
 $("description").textContent=(best(v)==v[col]?'Best available outcome preserved.':names[best(v)]+' becomes a '+names[v[col]].toLowerCase()+'.')+' '+(t==line.length-1?'This is the final move.':'');
 $("bar").max=line.length-1;$("bar").value=t;$("prev").disabled=t==6;$("next").disabled=t==line.length-1;$("jump").disabled=!errors.length;
 $("picks").innerHTML=[['Zero Guided',g],['Zero Direct',d],['ARENA Direct',a]].map(([n,c])=>'<article>'+n+'<span class="'+v[c]+'">Column '+(c+1)+' · '+names[v[c]]+'</span></article>').join('');
 $("marks").innerHTML=errors.map(p=>'<button class="'+(p===t?'active':'')+'" onclick="go('+p+')">'+who(i,p)+' '+(p+1)+'</button>').join('')||'No mistakes';
}
function go(p){t=p;show()}
function select(j){i=j;$("game").value=j;errors=mistakes(i);go(errors.find(p=>who(i,p)=='Guided')??6)}
$("game").innerHTML=games.map((s,j)=>'<option value="'+j+'">Game '+(j+1)+' · '+['Guided won','Draw','ARENA won'][+scores[j]]+'</option>').join('');
$("game").onchange=e=>select(+e.target.value);$("bar").oninput=e=>go(+e.target.value);$("next").onclick=()=>go(t+1);$("prev").onclick=()=>go(t-1);
$("jump").onclick=()=>go(errors.find(p=>p>t)??errors[0]);
select(games.findIndex((s,j)=>scores[j]=='2'&&mistakes(j).some(p=>{let [v,g,d,a]=states[s.slice(0,p)];return who(j,p)=='Guided'&&v[g]=='L'&&v[a]=='W'})));
</script></html>"""
(root / "review.html").write_text(page.replace("DATASET", data) + "\n")

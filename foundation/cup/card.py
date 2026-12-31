"""Render a self-contained local scorecard from verified CSVs."""

import csv
from pathlib import Path
import json

cup = Path(__file__).parent


def read(name):
    with (cup / "results" / name).open() as f:
        return list(csv.DictReader(f))


data = json.dumps(
    [read("events.csv"), read("paired.csv"), read("accuracy.csv")],
    separators=(",", ":"),
)
assert "<" not in data
page = """<!doctype html>
<html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Zero • Foundation Championship 1</title>
<style>
*{box-sizing:border-box}body{background:#fcfaf4;color:#142b2c;max-width:930px;margin:0 auto;padding:4vw 22px;font:16px/1.5 system-ui}
header{border-top:4px solid;padding-top:14px;text-transform:uppercase;letter-spacing:.15em;font-size:.8rem}
h1{font:normal clamp(36px,6vw,68px)/1 Georgia;margin:32px 0 12px}
button,select{padding:11px 15px;color:inherit;border:1px solid #516f68;background:none;border-radius:5px;font:inherit;cursor:pointer}
button[aria-pressed=true]{color:white;background:#145548}select{max-width:100%}
nav{display:flex;align-items:center;flex-wrap:wrap;gap:8px;margin:24px 0}
p{max-width:72ch}#cards{border-bottom:1px solid #a7b4aa}
article{display:grid;grid-template-columns:24% 1fr 15%;align-items:center;gap:8px 2%;padding:19px 0;border-top:1px solid #a7b4aa}
strong{font-size:clamp(16px,2.6vw,26px);text-align:right}
.track{background:linear-gradient(to right,#dae1d8 49.6%,#7d877d 49.6% 50.4%,#dae1d8 50.4%);height:28px;position:relative}
.range,.dot{position:absolute;top:50%;transform:translateY(-50%);background:#0c6855;height:4px}
.dot{width:14px;height:14px;margin-left:-7px;border-radius:50%;background:#093e31}
small{font-size:14px;grid-column:1/-1;font-variant-numeric:tabular-nums}
h2{margin:32px 0 8px;font:normal 25px Georgia}
details{margin:18px 0}summary{cursor:pointer}footer{padding-top:22px;border-top:1px solid #a7b4aa;font-size:14px}li{margin:7px 0}
@media(max-width:520px){article{grid-template-columns:1fr auto}.track{grid-column:1/-1;grid-row:2}h1{font-size:40px}body{padding:18px}button{padding:9px}}
</style>
<header>Zero / Foundation Championship 1</header>
<h1 id=title>Connect Four III</h1>
<p>Frozen incumbents · Stage 1 · Local review</p>
<nav aria-label="Match selection"><button id=c>Connect Four</button><button id=o>Othello</button><select id=event aria-label="Opponent and budget"></select></nav>
<h2 id=label></h2><p id=terms></p>
<section id=cards aria-live=polite></section>
<p>Dots show score, with draws worth half. The scale runs from 0 to 100% with a line at 50%. Bars show nominal 95% intervals over paired openings.</p>
<div id=compare></div>
<details><summary>Independently solved positions</summary><ul id=exact></ul></details>
<footer>One opening gives two games with colours reversed. Each interval describes a fixed player on this opening population. Near 0 or 100%, the normal approximation can be poor. No overall ranking or player promotion. See README.md for the registration and limitations.</footer>
<script>
const [events,deltas,exam]=DATA;
const el=id=>document.getElementById(id), f=n=>Number(n).toFixed(2);
function name(p){
 return ({azg:'AlphaZero General Direct',arena:'Native ARENA',uct:'Plain UCT',edax1:'Edax level 1',edax3:'Edax level 3',early:'Early Zero',persistence:'Recursive persistence'})[p]||p.replace('old-','Championship I ').replace(/(^| )[a-z]/g,x=>x.toUpperCase())
}
function key(r){
 if(r.opponent.startsWith('old-'))return 'Championship I · same role';
 let n=+r.opponent_sims, t=+r.cpu_target_us;
 return name(r.opponent)+(t?' · '+t/1000+' ms each':n?' · '+n+' simulations':r.opponent=='arena'?' · Direct':'')
}
let game;
function select(g){
 game=g;
 for(let k of ['c','o'])el(k).setAttribute('aria-pressed',String(k==g));
 el('title').textContent=g=='c'?'Connect Four III':'Othello I';
 let entries=[...new Set(events.filter(r=>r.game==g).map(key))];
 el('event').replaceChildren(...entries.map(k=>new Option(k,k)));
 if(g=='o')el('event').value='Plain UCT · 100 simulations';
 el('exact').innerHTML=exam.filter(r=>r.game==g).map(r=>'<li>'+name(r.player)+' · '+r.correct+' / '+r.tested+' optimal ('+f(100*r.correct/r.tested)+'%)</li>').join('');
 draw()
}
function draw(){
 let k=el('event').value, match=r=>r.game==game&&key(r)==k, rows=events.filter(match);
 el('label').textContent='Against '+k;
 el('terms').textContent=rows[0].pairs+' openings per entrant · '+(+rows[0].cpu_target_us?'Process CPU per turn.':'Direct plays without search. Guided and Champion use 100 simulations. Only clock events equalise CPU.');
 el('cards').innerHTML=rows.map(r=>{
 let l=Math.max(0,+r.lo), h=Math.min(100,+r.hi);
 return '<article><b>'+name(r.player)+'</b><div class=track><i class=range style="left:'+l+'%;width:'+(h-l)+'%"></i><i class=dot style="left:'+r.pct+'%"></i></div><strong>'+f(r.pct)+'%</strong><small>'+r.wins+' wins · '+r.draws+' draws · '+r.losses+' losses &nbsp; / &nbsp; 95% interval '+f(l)+'–'+f(h)+'%</small><small>Mean CPU per move · entrant '+f(r.player_mean_us)+' µs'+(r.opponent_mean_us?' · opponent '+f(r.opponent_mean_us)+' µs':'')+'</small></article>'
 }).join('');
 let d=deltas.filter(match);
 el('compare').innerHTML=d.length?'<h2>Paired differences</h2><ul>'+d.map(r=>'<li>'+name(r.plus)+' minus '+name(r.minus)+' &nbsp; '+f(r.pct)+' pp ['+f(r.lo)+', '+f(r.hi)+']</li>').join('')+'</ul>':''
}
el('event').onchange=draw;
for(let k of ['c','o'])el(k).onclick=()=>select(k);
select('c')
</script></html>
"""
(cup / "Scorecard.html").write_text(page.replace("=DATA;", "=" + data + ";"))

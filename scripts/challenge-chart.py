"""Standalone learning curve viewer. The audited CSV is the only data source."""

from pathlib import Path
import sys
import json
import csv

folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("results/challenge")
with (folder / "curves.csv").open() as f:
    data = [[k, *map(float, rest)] for k, *rest in list(csv.reader(f))[1:]]
page = """<!DOCTYPE html>
<html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Zero Arena · Self-play learning curves</title>
<style>
:root{color-scheme:dark;font:16px -apple-system,BlinkMacSystemFont,sans-serif;color:#f2f6ff;background:#0b1019}
body{max-width:990px;margin:auto;padding:4vw}h1{font-size:clamp(26px,4vw,46px);letter-spacing:-1px;margin:.35em 0}
b{color:#4ee1ef;letter-spacing:2px;font-size:12px}p,label,small{color:#b5c4d9;line-height:1.55}
main{background:#121c2b;border:1px solid #25364c;border-radius:18px;padding:2.5vw;margin:1.5em 0}
header,.legend{display:flex;gap:1.5em;flex-wrap:wrap;align-items:center}select{font:inherit;color:#ecf7ff;background:#23354b;padding:.45em;border:0;border-radius:7px}
svg{width:100%;font:14px -apple-system,sans-serif}table{width:100%;font-variant-numeric:tabular-nums;border-collapse:collapse}th,td{padding:.65em;text-align:right;border-bottom:1px solid #2a3849}
th:first-child,td:first-child{text-align:left}th{font-weight:500;color:#b5c4d9}.scroll{overflow:auto}.legend{font-weight:600;margin:1.4em 0 .2em}
</style>
<b>ZERO ARENA &nbsp; / &nbsp; CONNECT FOUR</b>
<h1>How fast did the players learn?</h1>
<p>Each generation adds 32 self-play games from an empty board. All players trained from scratch with 16 simulations per move. One run per architecture.</p>
<main><header>
<label>Player mode &nbsp;<select id=mode><option value=0>Direct</option><option value=16>16 simulations</option></select></label>
<label>Opponent &nbsp;<select id=opp><option value=100>MCTS 100</option><option value=300>MCTS 300</option><option value=1000>MCTS 1,000</option></select></label>
<label><input type=checkbox id=more> Include longer runs</label>
</header>
<div class=legend id=legend></div>
<svg viewBox="0 0 880 365" role=img aria-label="Score by games played. Values in the following table."></svg>
<div class=scroll><table></table></div>
<p id=sample></p></main>
<small>Each point is a score against conventional search. Both colours play the same openings. A win earns one point and a draw earns half. Missing entries have no measurement. The original tournament players are excluded from these learning curves.</small>
<script>
const data=RECORDS, $=s=>document.querySelector(s);
const teams=[['K','Knotrail Zero','#47def4'],['XS','Neural XS','#fcba54'],['S','Neural S','#ca94ff'],['M','Neural M','#8ee8a5']];
function update(){
 const sims=+$('#mode').value, opponent=+$('#opp').value;
 const rows=data.filter(r=>r[2]==sims&&r[3]==opponent&&($('#more').checked||r[1]<=256));
 const games=[...new Set(rows.map(r=>r[1]))].sort((a,b)=>a-b);
 const X=g=>70+(g-64)*770/(games.at(-1)-64), Y=y=>305-y*3.55;
 let chart='<text x="10" y="18" fill="#c1cde0">Score</text>';
 for(let y=0;y<=70;y+=10) chart+='<text x="50" y="'+(Y(y)+5)+'" text-anchor="end" fill="#acbbce">'+y+'%</text><path d="M65 '+Y(y)+' H845" stroke="'+(y==50?'#cad5e7':'#29384b')+'" stroke-dasharray="'+(y==50?'6 5':'0')+'"/>';
 for(let g of games)chart+='<text x="'+X(g)+'" y="329" fill="#bbcadb" text-anchor="middle">'+g+'</text>';
 chart+='<text x="450" y="358" fill="#c1cde0" text-anchor="middle">Self-play games</text>';
 let table='<tr><th>Self-play games</th>'+games.map(g=>'<th>'+g+'</th>').join('')+'</tr>';
 $('#legend').innerHTML=teams.map(([k,n,c])=>'<span style="color:'+c+'">● '+n+'</span>').join('');
 for(let [k,n,c] of teams){
  let a=rows.filter(r=>r[0]==k).sort((x,y)=>x[1]-y[1]);
  chart+='<polyline fill="none" stroke="'+c+'" stroke-width="2.7" points="'+a.map(r=>X(r[1])+','+Y(r[7])).join(' ')+'"/>';
  for(let r of a)chart+='<circle cx="'+X(r[1])+'" cy="'+Y(r[7])+'" r="5" stroke="#121c2b" fill="'+c+'"><title>'+n+' · '+r[1]+' games · '+r[4]+'W '+r[5]+'D '+r[6]+'L</title></circle>';
  table+='<tr><td style="color:'+c+'">'+n+'</td>'+games.map(g=>{let r=a.find(t=>t[1]===g);return '<td>'+(r?r[7].toFixed(1)+'%':'—')+'</td>'}).join('')+'</tr>';
 }
 $('svg').innerHTML=chart;$('table').innerHTML=table;
 $('#sample').textContent=(sims?'16 opening pairs · 32 games':'48 opening pairs · 96 games')+' per point. The dashed line marks parity. Small samples can cross it by chance.';
}
document.querySelectorAll('select,input').forEach(el=>el.onchange=update);update();
</script></html>"""
(folder / "curves.html").write_text(page.replace("RECORDS", json.dumps(data)) + "\n")

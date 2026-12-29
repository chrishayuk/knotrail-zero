"""Standalone graph explorer. Only structural references and aggregate outcomes."""

import csv
import json
from represent_data import root
from privileged_data import save


def read(name):
    with (root / (name + ".csv")).open() as f:
        return [list(map(int, row.values())) for row in csv.DictReader(f)]


def build():
    graph, fit, test = map(read, ["graph", "links-fit", "links-exam"])
    data = []
    for i, (g, f, t) in enumerate(zip(graph, fit, test, strict=True)):
        assert g[0] == f[0] == t[0] == i
        data.append(g + f[1:] + t[1:])
    assert len(data) == 256
    with (root / "accuracy.csv").open() as f:
        counts = {
            r["population"]: int(r["consequential"])
            for r in csv.DictReader(f)
            if r["name"] == "recursive" and r["plies"] == "all"
        }
    payload = {
        "rows": data,
        "sizes": [counts[k] for k in ("fit", "held", "public", "fresh")],
    }
    save(
        root / "inspect.html",
        page.replace("__PAYLOAD__", json.dumps(payload, separators=(",", ":"))),
    )


page = """<!doctype html>
<html lang="en"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Knotrail Zero · Which connections help?</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1150px;padding:3vw;background:#f5f6f3;color:#193046;font:16px/1.52 -apple-system,system-ui,sans-serif}h1,h2,p{margin:.4em 0}h1{font-size:clamp(26px,3vw,42px);line-height:1.18;letter-spacing:-.03em}h2{font-size:22px}header{max-width:820px;margin-bottom:24px}small,.caption{font-size:13px;color:#546773}strong{font-weight:650}header strong{color:#096861;letter-spacing:.12em;font-size:12px}
main{display:grid;grid-template-columns:1.1fr 1fr;gap:18px}section{border:1px solid #dbe2e4;background:white;border-radius:16px;padding:20px;min-width:0}select,button{color:inherit;background:#eff3f5;border:0;border-radius:6px;cursor:pointer;padding:6px;font:inherit}button:hover,button:focus-visible{outline:2px solid #304a67}label{display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap;font-size:14px}select{max-width:100%;font-weight:600}#map{display:grid;grid-template-columns:repeat(16,minmax(0,1fr));gap:3px;margin:16px 0}#map button{padding:0;font:500 clamp(9px,1.03vw,12px) ui-monospace,monospace;border-radius:4px;aspect-ratio:1}#map .selected{outline:3px solid #152841;outline-offset:0}#map .parent{box-shadow:inset 0 0 0 2px #9264c9}#map .reader{box-shadow:inset 0 0 0 2px #1364b7}
.stats{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap;font-size:14px;margin-bottom:10px}.stats b{font-size:26px;color:#103e50}.links{display:flex;flex-wrap:wrap;gap:5px;margin:6px 0 15px}.links button,.links span{font-size:13px;border-radius:5px;padding:5px 8px;background:#f4f6f8}.links button{background:#e2ecf8;color:#144f8d}.links button.up{background:#f2eafa;color:#633c99}.key{display:flex;flex-wrap:wrap;gap:12px;font-size:13px}.key span:before{content:'';display:inline-block;width:10px;height:10px;background:var(--ink);border-radius:2px;margin-right:5px}table{font-size:14px;font-variant-numeric:tabular-nums;border-collapse:collapse;width:100%;margin:16px 0}td,th{text-align:right;border-bottom:1px solid #e1e5e9;padding:7px 3px}td:first-child,th:first-child{text-align:left}tr.active{background:#edf4f7}.good{color:#06685b}.bad{color:#a34125}footer{padding:18px 0 28px;max-width:920px;color:#4a6373;font-size:14px}
@media(max-width:830px){main{grid-template-columns:1fr}#map button{font-size:clamp(8px,2vw,13px)}}@media(max-width:475px){section{padding:11px}#map{gap:2px}table{font-size:12px}}
</style>
<header><strong>KNOTRAIL ZERO &nbsp; / &nbsp; REPRESENT</strong><h1>Which connections help?</h1>
<p>Each square is one learned table. Choose a table to see what happens when it keeps its own move score but passes a neutral signal to every later table that reads it.</p></header>
<main><section><label>Colour by net contribution<select id="panel"><option>Training</option><option selected>Held-out self-play</option><option>Public solver</option><option>Fresh opponent turns</option></select></label>
<div id="map"></div>
<div class="key"><span style="--ink:#197568">Helps</span><span style="--ink:#bc5635">Hurts</span><span style="--ink:#d7dfe1">Net zero</span><span style="--ink:#f0f1ee">No readers</span></div>
<p class="caption" id="caption"></p>
<div class="key"><span style="--ink:#9264c9">Input table</span><span style="--ink:#1364b7">Reads this table</span></div>
</section><section id="detail" aria-live="polite"></section></main>
<footer><b>How to read the experiment.</b> Each row counts consequential decisions where legal moves differ in perfect-play outcome. “Helps” counts decisions that go wrong when the signal is neutralised. “Hurts” counts decisions that improve. A move can change without changing its outcome. The effects overlap and cannot be added across tables. Neutralising one signal can create unfamiliar inputs downstream. Fresh positions come from ARENA’s turns in the recursive player’s matches. Training counts use original orientations. IDs start at zero.</footer>
<script>
const {rows,sizes}=__PAYLOAD__;
const map=document.getElementById('map'),detail=document.getElementById('detail'),panel=document.getElementById('panel');
const fmt=n=>n.toLocaleString('en-US'),sign=n=>n>0?'+'+fmt(n):fmt(n);
const label=['Training','Held out','Public','Fresh'];
const parents=r=>r.slice(3,7).filter(x=>x>=286).map(x=>x-286);
const children=i=>rows.filter(r=>parents(r).includes(i)).map(r=>r[0]);
function input(x){
 if(x>=286)return '<button class="up" data-i="'+(x-286)+'">Table '+(x-286)+'</button>';
 let dx=x%13-6,dy=Math.floor((x%143)/13)-5;
 return '<span>'+(x>=143?'Landing':'Cell')+' ('+sign(dx)+', '+sign(dy)+')</span>';
}
let current=8;
const cells=rows.map((r,i)=>{let b=document.createElement('button');b.textContent=i;b.dataset.i=i;map.appendChild(b);return b;});
function show(i){
 current=i;
 let r=rows[i],k=panel.selectedIndex,above=parents(r),below=children(i);
 let net=x=>x[11+4*k],top=Math.max(1,...rows.map(x=>Math.abs(net(x))));
 rows.forEach((x,j)=>{
 let n=net(x),b=cells[j],v=Math.sqrt(Math.log1p(Math.abs(n))/Math.log1p(top));
 b.style.background=!x[2]?'#f0f1ee':n===0?'#d7dfe1':'hsl('+(n>0?'171 60% ':'14 60% ')+(94-68*v)+'%)';
 b.style.color=v>.85?'white':'#1c374c';b.title='Table '+j+' · '+sign(n)+' net decisions';
 b.setAttribute('aria-label',b.title);b.setAttribute('aria-pressed',j===i);
 b.className=j===i?'selected':above.includes(j)?'parent':below.includes(j)?'reader':'';
 });
 document.getElementById('caption').textContent=fmt(sizes[k])+' decisions. Darker squares show larger effects on a logarithmic scale within this population.';
 detail.innerHTML='<small>COMPUTATIONAL HISTORY</small><h2>Table '+i+'</h2><div class="stats"><span><b>'+r[1]+'</b> depth</span><span><b>'+r[2]+'</b> readers</span><span><b>'+r[7]+'</b> nonzero scores</span></div><strong>Reads four inputs</strong><div class="links">'+r.slice(3,7).map(input).join('')+'</div><p class="caption">Offsets are relative to the candidate landing cell. Positive values go right and up.</p><table><thead><tr><th>Panel</th><th>Changed</th><th>Helps</th><th>Hurts</th><th>Net</th></tr></thead><tbody>'+label.map((l,j)=>{
 let [change,h,b,n]=r.slice(8+4*j,12+4*j);return '<tr class="'+(k===j?'active':'')+'"><td>'+l+'</td><td>'+fmt(change)+'</td><td>'+fmt(h)+'</td><td>'+fmt(b)+'</td><td class="'+(n>0?'good':'bad')+'"><b>'+sign(n)+'</b></td></tr>';}).join('')+'</tbody></table><strong>Direct readers</strong><div class="links">'+(below.map(x=>'<button data-i="'+x+'">'+x+'</button>').join('')||'<span>Only contributes its move score</span>')+'</div>';
}
document.addEventListener('click',e=>{if(e.target.dataset.i!==undefined)show(Number(e.target.dataset.i))});
panel.onchange=()=>show(current);show(current);
</script></html>
"""

if __name__ == "__main__":
    build()

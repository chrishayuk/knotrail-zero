"""Render the paired comparisons offline. Only aggregate counts enter the page."""
from pathlib import Path
from sys import argv
import json

out = Path(argv[1]) if len(argv) > 1 else Path("results/trust")
seeds = [101, 102, 103, 1, 2, 3]
names = ["full", "n1", "n2", "n5", "n10", "n25", "n50", "draft", "adaptive"]
data = {}


def rows(name):
    return [line.split() for line in (out / (name + ".txt")).read_text().splitlines()[1:]]


for s in seeds:
    bank = {m: [[0, 0] for _ in range(6)] for m in names}
    for pop, src, m, n, b, g, l, w in rows(f"scores-{s}"):
        i = {"fit": 0, "wave0": 1, "wave1": 3}[pop] + int(src)
        bank[m][i] = [int(g), int(l)]
        bank[m][6:] = [int(n)]
    for m, panel, wins, kept, g, l, *_ in rows(f"audit-{s}"):
        if m in bank:
            bank[m][5][0] += int(g)
            bank[m][5][1] += int(l)
    for m, wins, mirrored, both, gains, retained, still, *_ in rows(f"mirror-{s}"):
        if m in bank:
            assert int(gains) == bank[m][5][0]
            bank[m].extend([int(retained), int(still)])
    data[str(s)] = bank

page = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>TRUST · Which distinctions transfer?</title>
<style>
*{box-sizing:border-box}body{margin:auto;padding:4vw;max-width:1080px;background:#f7f6ef;color:#16323d;font:17px/1.45 system-ui}
h1{font:600 clamp(2em,5vw,3.6em)/1.05 Georgia;letter-spacing:-.04em;margin:.35em 0}
header{font:bold 14px monospace;letter-spacing:.12em;color:#086758}
p{max-width:77ch}label{display:inline-block;margin:0 1em 1em 0}select{display:block;padding:9px;font:inherit;color:inherit;background:white;border:1px solid #789598;border-radius:5px}
table{border-collapse:collapse;width:100%;text-align:right;font-variant-numeric:tabular-nums}
th,td{padding:.6em;border-bottom:1px solid #bdcdc7}th:first-child,td:first-child{text-align:left;padding-left:0}
th{font-size:.85em}.gain{color:#05694f}.loss{color:#a73828}small{color:#49616a}section{overflow-x:auto}
output{display:block;background:#e5efe8;padding:1em;border-left:4px solid #086758;margin:1em 0}
a{color:#086758}.bars{display:flex;min-width:140px;background:linear-gradient(to right,transparent 49.6%,#899695 49.6% 50.4%,transparent 50.4%);height:19px}
.bars span{width:50%;display:flex}.bars span:first-child{justify-content:flex-end}.bars i{background:#a73828}.bars span+span i{background:#087959}
</style>
<header>KNOTRAIL ZERO &nbsp; / &nbsp; TRUST</header>
<h1>Which distinctions transfer?</h1>
<p>A guarantee means a direct player wins against every legal defence. Follow the same rule set from its training games through two qualification waves and the sealed examination. Every comparison uses frozen A+B on the same boards.</p>
<label>Player<select id="method"></select></label>
<label>Training history<select id="history"><option value="all">All six</option></select></label>
<output id="message" aria-live="polite"></output>
<section><table><thead><tr><th>Population</th><th class="loss">Lost</th><th>vs A+B</th><th class="gain">Gained</th><th>Net</th></tr></thead><tbody id="rows"></tbody></table></section>
<p><small>Bars share a scale within the selected view. Counts are history–board pairs. The populations differ in size and difficulty. Each qualification source contains 4,096 roots per wave. The sealed set has 2,400 forced-win roots shared by all six histories.</small></p>
<p id="reflection"></p>
<p>The draft uses evidence from wave one. Wave two can veto it. Adaptive players revert to A+B in rejected histories. Only history 102 passed. A zero change with no active rules is abstention.</p>
<a href="README.md">Research notes</a> &nbsp; <a href="summary.txt">Full counts</a>
<script>
const records=DATA, $=id=>document.getElementById(id);
const choices={full:'Unfiltered',n1:'At least 1 family',n2:'At least 2 families',n5:'At least 5 families',n10:'At least 10 families',n25:'At least 25 families',n50:'At least 50 families',draft:'Qualification draft',adaptive:'Adaptive'};
for(const [k,n] of Object.entries(choices)) $('method').add(new Option(n,k));
for(const k of Object.keys(records)) $('history').add(new Option(k,k));
const labels=['Acquisition','Wave 1 · weak search','Wave 1 · uniform','Wave 2 · weak search','Wave 2 · uniform','Sealed'];
function update(){
 const s=$('history').value,m=$('method').value;
 const items=(s==='all'?Object.values(records):[records[s]]).map(b=>b[m]);
 const total=f=>items.reduce((t,v)=>t+f(v),0);
 const pairs=labels.map((_,i)=>[total(v=>v[i][0]),total(v=>v[i][1])]);
 const max=Math.max(1,...pairs.flat()), n=total(v=>v[6]);
 const delta=x=>x>0?'+'+x:String(x);
 $('message').textContent=n? n+' retained exception leaves across '+items.filter(v=>v[6]).length+' of '+items.length+' selected histories. Sealed net change '+delta(pairs[5][0]-pairs[5][1])+'.':'No exceptions qualify. This is A+B.';
 $('rows').innerHTML=pairs.map(([g,l],i)=>`<tr><td>${labels[i]}</td><td class="loss">${l}</td><td><div class="bars"><span><i style="width:${100*l/max}%"></i></span><span><i style="width:${100*g/max}%"></i></span></div></td><td class="gain">${g}</td><td>${delta(g-l)}</td></tr>`).join('');
 $('reflection').textContent=pairs[5][0]? 'On reflection, '+total(v=>v[7])+' of '+pairs[5][0]+' sealed gains still won. Of those, '+total(v=>v[8])+' still beat A+B on the reflected board.':'There were no new sealed wins to reflect.';
}
$('method').onchange=$('history').onchange=update;update();
</script></html>
"""
(out / "explorer.html").write_text(page.replace("DATA", json.dumps(data, separators=(",", ":"))))

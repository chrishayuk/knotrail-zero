"""Offline comparison of historical strength, bank availability and realised wins."""
from pathlib import Path
import json

out=Path('results/specialise')
def rows(name):
    for row in (out/(name+'.txt')).read_text().splitlines()[1:]:
        yield row.split()
data={}
for seed in (101,102,103,1,2,3):
    history=[list(map(int,r)) for s,*r in rows('profile') if int(s)==seed]
    wins=[int(f,16) for s,n,i,p,k,f,z,t in rows('oracle') if int(s)==seed and n=='100']
    assert len(wins)==600 and len(history)==100
    for j,r in enumerate(history):
        r.extend([sum(bool(x&(1<<j)) for x in wins), sum(bool(x&((1<<(j+1))-1)) for x in wins)])
    sealed={}
    for s,g,m,n,*r in rows('sealed'):
        if int(s)==seed:
            sealed.setdefault(m,[]).append(list(map(int,r)))
    data[seed]=dict(history=history,results=sealed)
page=r'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Knotrail Zero · The specialist experiment</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;padding:30px 18px 56px;max-width:920px;font:16px/1.5 system-ui;color:#e7eeec;background:#0b222a}
small{letter-spacing:.15em;color:#9ccec3}h1{font-size:clamp(30px,5vw,44px);letter-spacing:-.04em;line-height:1.1;margin:14px 0}
h2{font-size:21px;margin:0}p{color:#bdd2d6;margin:8px 0 16px}
section{border:1px solid #34535e;border-radius:14px;margin-top:18px;padding:18px;background:#102e37}
select{background:#0b222a;color:white;font:inherit;border:1px solid #54717a;border-radius:8px;padding:6px;max-width:100%}
nav,.flex{display:flex;gap:14px;justify-content:space-between;align-items:center;flex-wrap:wrap}
label{display:flex;align-items:center;gap:8px;flex-wrap:wrap}input{width:100%;accent-color:#84ddc4}
.chart{margin-top:8px}svg{width:100%;display:block;overflow:visible}text{fill:#c6d8da;font-size:14px}
strong,output{font-weight:600;color:#ffce78}#stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(116px,1fr));gap:12px}b{display:block;font-size:23px}
.tip{font-size:14px;margin:14px 0 0}#summary{margin:8px 0}#key{font-size:14px}
</style>
<small>KNOTRAIL ZERO &nbsp; / &nbsp; SPECIALISE</small>
<h1>What can the specialists do together?</h1>
<p>Each player has a fixed set of moves to choose from. The oracle can look ahead to see which choices win. The deployed player chooses from the current board alone.</p>
<nav><label>Training seed <select id="seed"></select></label><label>Direct player <select id="method">
<option value="teacher">Learned selector</option><option value="equal">Equal phases</option><option value="mid">Midpoint</option><option value="random">Random by board</option><option value="latest">Latest specialist</option><option value="first">First specialist</option></select></label></nav>
<section><h2>Five hundred steps of prospective training</h2><p>Guaranteed wins on 600 held-out positions. The lines use the same specialists at each date.</p>
<div id="key"><span style="color:#87e2c4">● Switch at every decision</span> &nbsp; <span style="color:#80bcff">● Pick once per root</span> &nbsp; <span style="color:#ffce78">● Direct player</span></div>
<div class="chart" id="trajectory"></div>
<label>Step <output id="step"></output></label><input type="range" min="0" max="4" value="4" id="date" aria-label="Prospective training checkpoint">
<div id="summary"></div><div id="stats"></div>
<p class="tip">Kept, lost and added compare the selected player with its own step-100 guarantees. The oracle curves are diagnostic ceilings. Both use hindsight.</p></section>
<section><h2>Where do strong historical policies appear?</h2>
<p>These are the 100 archived consolidation checkpoints from a separate training history, evaluated on 600 open roots.</p>
<label>Measure <select id="metric"><option value="8">Complete guarantees</option><option value="9">Union through this step</option><option value="1">Opening points</option><option value="2">Middle points</option><option value="3">Late points</option><option value="4">Draws preserved</option><option value="6">Winning moves retained</option></select></label>
<div class="chart" id="archive"></div><label>Step <output id="generation"></output></label><input id="age" type="range" min="0" max="99" value="0" aria-label="Historical policy">
<p id="details"></p><p class="tip">Phase scores use the selected checkpoint only in that interval and the last policy elsewhere, with 96 games per point. Treat fluctuations as exploratory. Draw and win measures test a single move in independently solved positions.</p></section>
<script>
const data=PAYLOAD,$=id=>document.getElementById(id);
$("seed").innerHTML=Object.keys(data).sort((a,b)=>(+a<100)-(+b<100)||a-b).map(s=>'<option>'+s+'</option>').join('');
const colours=['#87e2c4','#80bcff','#ffce78'];
function chart(dest,series,at,start,delta){
 const size=series[0].length,top=Math.max(1,...series.flat()),X=i=>42+i*624/(size-1),Y=v=>184-158*v/top;
 let html='<svg viewBox="0 0 692 220" role="img" aria-label="'+dest+' by step">';
 for(let v of [0,Math.round(top/2),top])html+='<text x="32" text-anchor="end" y="'+(Y(v)+5)+'">'+v+'</text><path stroke="#365761" d="M42 '+Y(v)+'H666"/>';
 html+='<path stroke="#92a7ab" stroke-dasharray="4 4" d="M'+X(at)+' 15V184"/>';
 for(let i of size===5?[0,1,2,3,4]:[0,19,39,59,79,99])html+='<text text-anchor="middle" x="'+X(i)+'" y="208">'+(start+delta*i)+'</text>';
 series.forEach((line,i)=>{
 const c=colours[series.length===1?2:i];
 html+='<polyline stroke-linejoin="round" fill="none" stroke-width="2.5" stroke="'+c+'" points="'+line.map((v,j)=>X(j)+','+Y(v)).join(' ')+'"/><circle fill="'+c+'" cx="'+X(at)+'" cy="'+Y(line[at])+'" r="5"/>'});
 $(dest).innerHTML=html+'</svg>'
}
function show(){
 const {history,results}=data[$('seed').value],i=+$('date').value,j=+$('age').value,m=+$('metric').value;
 const lines=['flexible','whole',$('method').value].map(k=>results[k].map(v=>v[4]));
 chart('trajectory',lines,i,100,100);$('step').textContent=(i+1)*100;
 const [base,kept,lost,added,total]=results[$('method').value][i];
 $('summary').textContent='With hindsight, switching guarantees '+lines[0][i]+' wins and choosing once guarantees '+lines[1][i]+'.';
 $('stats').innerHTML=[['Direct wins',total],['Kept of '+base,kept],['Lost',lost],['Added',added]].map(([k,v])=>'<div>'+k+'<b>'+v+'</b></div>').join('');
 const y=history.map(r=>m>=8?r[m]:+(100*r[m]/(m<4?192:r[m+1])).toFixed(2));
 chart('archive',[y],j,5,5);$('generation').textContent=history[j][0];
 $('details').textContent='Selected value '+y[j]+(m>=8?' wins':'%')+'. This player guarantees '+history[j][8]+' wins. The union of all policies up to this point covers '+history[j][9]+'.'
}
for(let id of ['seed','method','date','metric','age'])$(id).oninput=show;
show();
</script></html>'''
(out/'explorer.html').write_text(page.replace('PAYLOAD',json.dumps(data,separators=(',',':'))))

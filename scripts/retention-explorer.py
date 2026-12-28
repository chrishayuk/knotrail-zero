"""Make the offline loss explorer from the published-revision audit."""
from pathlib import Path
import json

root = Path(__file__).resolve().parents[1] / "results" / "retention"


def rows(name):
    return [s.split() for s in (root / f"{name}.txt").read_text().splitlines()
            if not s.startswith("#")]


def choices(value):
    return [] if value == "-" else value.split(",")


history = {int(g): commit for g, commit, _ in rows("history")}
changes = {}
for g, kind, key, old, new, *counts in rows("interventions"):
    changes[f"{g}/{kind if key == 'all' else key}"] = list(map(int, counts))

replay = {(r[2], r[3]): r[-1] == "1" for r in rows("answers") if r[:2] == ["open", "3"]}
cases = []
for kind, idx, answers, first, last, mine, theirs, a, b, fixes, later, shifts in rows("lost"):
    board = []
    for y in reversed(range(6)):
        for x in range(7):
            mask = 1 << (8 * y + x)
            board.append(1 if mask & int(mine) else 2 if mask & int(theirs) else 0)
    assert not any(board[x] for x in [int(a), int(b)])
    candidates = list(dict.fromkeys(choices(fixes) + choices(later)
                      + [s.split(":")[0] for s in choices(shifts)]))
    assert candidates and all(f"{first}/{k}" in changes for k in candidates)
    cases.append(dict(kind=kind, idx=int(idx), answers=answers, g=int(first),
                      board=board, before=int(a), after=int(b), fixes=choices(fixes),
                      later=choices(later), options=candidates, replay=replay[kind, idx]))
data = json.dumps(dict(cases=cases, history=history, changes=changes), separators=(",", ":"))

html = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>How Zero forgot · Knotrail Zero</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#0c1521;color:#ecf1fb;font:16px/1.5 system-ui,sans-serif}
main{max-width:1120px;margin:3vh auto;padding:24px}h1{font-size:clamp(30px,5vw,58px);letter-spacing:-.05em;margin:12px 0 6px}
h2{font-size:21px;margin:0 0 16px}p{color:#b5c5d8;margin:5px 0 18px}
small,header,footer{font:13px/1.6 ui-monospace,monospace;letter-spacing:.06em;color:#9aacbe}
header{color:#51e3ca}section{display:grid;grid-template-columns:1fr 1fr;gap:18px}
article{padding:24px;background:#142334;border-radius:16px;border:1px solid #274157}
select,button{background:#20384e;border:1px solid #48627e;color:white;font:inherit;border-radius:8px;padding:10px 12px;cursor:pointer}
button:hover,select:hover{border-color:#51e3ca}nav{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:24px 0}
#pick{flex:1}#board{display:grid;grid-template-columns:repeat(7,1fr);gap:6px;margin:12px auto;width:min(100%,400px)}
#board i{aspect-ratio:1;border-radius:50%;background:#08121d;display:grid;place-items:center;font:600 20px system-ui}
#board b{text-align:center;color:#90a6bd;font-weight:500}
#board .mine{background:#ffcd69}#board .theirs{background:#779aff}
#board .from{box-shadow:inset 0 0 0 3px #51e3ca;color:#51e3ca}#board .to{box-shadow:inset 0 0 0 3px #ff8f82;color:#ff8f82}
.good{color:#51e3ca}.bad{color:#ff8f82}#history{display:grid;grid-template-columns:repeat(11,1fr);gap:4px;margin:10px 0 18px}
#history div{font:600 14px/2.2 ui-monospace,monospace;text-align:center;border-radius:5px;background:#20384e}
#history .first{outline:2px solid #ff8f82}#term{width:100%;margin:8px 0 18px}.stats{display:flex;gap:16px;margin:12px 0}
.stats div{flex:1;border-top:1px solid #3c5368;padding-top:10px;color:#b5c5d8}.stats strong{font-size:36px;display:block}
footer{margin-top:16px}#result{min-height:64px}
@media(max-width:760px){main{padding:14px}section{grid-template-columns:1fr}article{padding:16px}}
</style>
<main><header>KNOTRAIL ZERO &nbsp; / &nbsp; CONNECT FOUR &nbsp; / &nbsp; SEED 3</header>
<h1>How Zero forgot</h1>
<p>Explore 202 answers that were correct at generation 5 and wrong at generation 15.</p>
<nav><select id="kind" aria-label="Capability"></select><button id="prev" aria-label="Previous loss">←</button>
<select id="pick" aria-label="Lost answer"></select><button id="next" aria-label="Next loss">→</button></nav>
<section><article><h2 id="heading"></h2><div id="board"></div>
<p style="text-align:center"><span style="color:#ffcd69">● Zero to play</span> &nbsp; <span style="color:#779aff">● Opponent</span></p>
<div id="moves"></div><p id="note"></p><p id="replay"></p><small id="revision"></small></article>
<article><h2>Which change mattered?</h2><small>GENERATION &nbsp; · &nbsp; <span class="good">CORRECT</span> &nbsp; <span class="bad">MISSED</span></small>
<div id="history"></div><label for="term">Reverse one change from the first loss</label>
<select id="term"></select><div id="result" aria-live="polite"></div>
<div class="stats"><div><strong class="good" id="saved"></strong>Earlier answers recovered</div>
<div><strong class="bad" id="cost"></strong>Later gains sacrificed</div></div>
<p>These counts cover all 202 losses and all 187 gains. The intervention subtracts the original weight change from generation 15, preserving later updates.</p>
</article></section>
<footer>Recorded interventions · No retraining · Each position uses the side to move as Zero. Board columns are numbered 1–7. Task IDs and term IDs start at zero.</footer></main>
<script>
const {cases,history:commits,changes}=__DATA__;
const el=id=>document.getElementById(id);
const names={double:"Create a double threat",exam:"Keep the solved outcome",win:"Win immediately",block:"Block the opponent",prevent:"Prevent a double threat",prepare:"Prepare a five-ply win",force:"Force a longer win"};
function options(node,items){node.replaceChildren(...items.map(([value,text])=>new Option(text,value)))}
options(el('kind'),Object.entries(names).map(([k,v])=>[k,v+' ('+cases.filter(c=>c.kind===k).length+')']));
const current=()=>cases[+el('pick').value];
function impact(){
 const c=current(),k=el('term').value,counts=changes[c.g+'/'+k];
 const message=(xs,t)=>'<span class="'+(xs.includes(k)?'good':'bad')+'">'+t+' · '+(xs.includes(k)?'Recovered':'Still missed')+'</span>';
 el('result').innerHTML=message(c.fixes,'At first loss')+'<br>'+message(c.later,'At generation 15');
 el('saved').textContent=counts[2];el('cost').textContent=counts[3];
}
function draw(){
 const c=current();el('heading').textContent='First loss at generation '+c.g;
 let board=Array.from({length:7},(_,i)=>'<b>'+(i+1)+'</b>').join('');
 c.board.forEach((x,i)=>{
 let style=['','mine','theirs'][x],txt='';
 if(!x&&(i>=35||c.board[i+7])){if(i%7===c.before){style='from';txt='A'}if(i%7===c.after){style='to';txt='B'}}
 board+='<i class="'+style+'">'+txt+'</i>';
 });
 el('board').innerHTML=board;
 el('moves').innerHTML='<b class="good">A · Column '+(c.before+1)+'</b> at generation '+(c.g-1)+'<br><b class="bad">B · Column '+(c.after+1)+'</b> at generation '+c.g;
 el('note').textContent=c.kind==='force'?'First different move along the two lines. The outcome is scored at the end.':'Both policies faced the same board without search.';
 el('replay').textContent='Selected replay policy · '+(c.replay?'Recovered this answer':'Still missed this answer');
 el('replay').className=c.replay?'good':'bad';
 el('revision').textContent='KNOTRAIL  '+commits[c.g].slice(0,16);
 el('history').innerHTML=[...c.answers].map((a,i)=>'<div class="'+(a==='1'?'good':'bad')+(i+5===c.g?' first':'')+'">'+(i+5)+'</div>').join('');
 options(el('term'),c.options.map(k=>[k,k==='drift'?'All existing weight changes':k==='new'?'All new terms':'Term '+k]));
 impact();
}
function filter(){
 options(el('pick'),cases.map((c,i)=>[i,c]).filter(([i,c])=>c.kind===el('kind').value).map(([i,c])=>[i,'Task '+c.idx+' · Gen '+c.g]));
 draw();
}
function step(n){const s=el('pick');s.selectedIndex=(s.selectedIndex+n+s.length)%s.length;draw()}
el('kind').onchange=filter;el('pick').onchange=draw;el('term').onchange=impact;
el('prev').onclick=()=>step(-1);el('next').onclick=()=>step(1);
filter();el('pick').value=cases.findIndex(c=>c.kind==='double'&&c.idx===1452);draw();
</script></html>"""
(root / "explorer.html").write_text(html.replace("__DATA__", data))

from audit import out, read, json

doc = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Beyond the shortlist · Knotrail Zero</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#f3f2e9;background:#101b20;font:17px/1.5 system-ui,sans-serif}
main{width:min(1170px,92%);margin:0 auto;padding:4vh 0}header,footer,nav,.line{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}
header,footer,small{color:#9fcdbe;font:600 13px/1.6 ui-monospace,monospace;letter-spacing:.06em}
button,select{color:inherit;font:inherit;background:#16272c;border:1px solid #466166;border-radius:9px;padding:10px 15px;cursor:pointer}
button:hover,select:hover{border-color:#efc47e}button[aria-pressed=true]{background:#f1c67d;border-color:#f1c67d;color:#101b20}button:disabled{opacity:.4;cursor:default}
h1{font-size:clamp(34px,3.8vw,60px);line-height:1.1;letter-spacing:-.045em;margin:.55em 0}
article{display:grid;grid-template-columns:1fr 1fr;gap:6%;align-items:center}
#grid{display:grid;grid-template-columns: .46fr repeat(8,1fr);gap:2px;align-items:center;text-align:center;font:15px ui-monospace,monospace;color:#aed3cb}
i{background:#236757;aspect-ratio:1;display:flex;align-items:center;justify-content:center;border-radius:3px;position:relative}
i:before{display:block;content:"";width:79%;aspect-ratio:1;border-radius:50%}
.X:before{background:#0d1518;box-shadow:0 2px 3px #123}
.O:before{background:#f8f6ed;box-shadow:0 2px 3px #123}
.last:before,.next:before{outline:3px solid #ffd18a;outline-offset:1px}
.next:after{content:"";background:#ffd18a;border-radius:100%;width:16%;aspect-ratio:1;position:absolute}
h2{font-size:clamp(25px,2.4vw,34px);line-height:1.2;letter-spacing:-.03em;margin:14px 0 8px}
p{margin:8px 0 20px;color:#bed1d4}nav{justify-content:flex-start;margin:8px 0 18px}
select{width:100%;margin:8px 0 16px}#verdict{margin:6px 0 12px;padding:16px 18px;background:#193039;border-radius:12px}
#verdict b{color:#f1c67d;font-size:23px}#trail{font:14px/1.6 ui-monospace,monospace;color:#f0d6ae;min-height:1.6em}
footer{margin-top:25px;padding-top:12px;border-top:1px solid #344a52;letter-spacing:0}
@media(max-width:850px){main{max-width:580px;padding:20px 0}article{display:block}section{margin-top:16px}body{font-size:16px}button{padding:9px 12px}#grid{font-size:12px}}
</style><main>
<header><span>KNOTRAIL ZERO / FOUNDATION 2</span><nav style="margin:0" id="boards"><button>70</button><button>488</button><button>14</button></nav></header>
<h1 id="title"></h1>
<article><div><div id="grid" role="img"></div>
<div class="line" style="margin-top:15px"><button id="prev">← Back</button><span id="step"></span><button id="next">Next →</button><button id="reset">Reset</button></div></div>
<section>
<small id="ids"></small><h2 id="first"></h2><p id="intro"></p>
<small>TEACHERS FOR THE SIX-EMPTY SCORER</small>
<nav id="teachers"><button>Neither</button><button>Two</button><button>Four</button><button>Both</button></nav>
<label for="run"><small>EXECUTION</small></label>
<select id="run"><option value="full">Play the full strategy</option><option value="child">Use only the final acquisition</option><option value="early">Use only the two earlier acquisitions</option><option value="noMiddle">Withdraw the four-empty scorer</option><option value="noFirst">Withdraw the two-empty scorer</option><option value="linear">Play the additive control</option></select>
<div id="verdict" aria-live="polite"><b id="result"></b><div id="explain"></div></div>
<div id="trail"></div>
</section></article><footer><span>Black to move · Recorded worst reply line · ← → advance · R reset</span><span>Selected examples · Independent endgame examination</span></footer>
</main><script>
const data=RAW_RECEIPTS, $=x=>document.getElementById(x),buttons=id=>[...$(id).children];
const titles=["The move nobody offered","What did the teachers change?","When both teachers make it worse"];
const tips=["All six fresh fits chose H5, the only winning move. Try the final acquisition alone. Can it finish the win?","The same roots and opponent tapes taught four variants. Toggle the earlier scorers used during teaching. Both were needed here. Only one of six fits won this board.","In this fit, either earlier teacher alone preserves the win. Enabling both loses it. This is a selected counterexample."];
let b=0,mask=3,pos=0;
const sq=m=>m===64?"pass":"ABCDEFGH"[m%8]+(1+Math.floor(m/8));
function render(){
const d=data[b],role=$("run").value,r=d.runs[role==="full"?mask:role],s=r.states[pos];
$("title").textContent=titles[b];$("ids").textContent="BOARD "+d.board+" / FIT "+d.fit;
$("first").textContent="Earlier moves · "+d.offers.join(" / ");$("intro").textContent=tips[b];
buttons("teachers").forEach((t,i)=>t.setAttribute("aria-pressed",role==="full"&&mask===i));
buttons("boards").forEach((t,i)=>t.setAttribute("aria-pressed",b===i));
const grid=$("grid");grid.replaceChildren();
for(const letter of " ABCDEFGH"){let z=document.createElement("span");z.textContent=letter;grid.append(z)}
for(let i=0;i<64;i++){
if(i%8===0){let n=document.createElement("span");n.textContent=1+i/8;grid.append(n)}
let tile=document.createElement("i");tile.className=(s[i]==="."?"":s[i])+(pos===0&&r.line[0]===i?" next":r.line[pos-1]===i?" last":"");grid.append(tile)}
grid.setAttribute("aria-label","X black, O white. "+s.match(/.{8}/g).join(" "));
$("prev").disabled=pos===0;$("next").disabled=pos===r.line.length;
$("step").textContent=pos===0?"Black to play":pos+" / "+r.line.length+" · "+sq(r.line[pos-1]);
$("result").textContent=sq(r.line[0])+" · "+(r.margin>0?"Guaranteed win":r.margin<0?"Can lose":"Can be held to a draw");
$("explain").textContent="Against the strongest reply, this strategy "+(r.margin>0?"wins by "+r.margin:r.margin<0?"loses by "+(-r.margin):"draws")+".";
$("trail").textContent=r.line.slice(0,pos).map(sq).join(" ")||"Ring marks the proposed move.";
}
function start(m=3){mask=m;pos=0;$("run").value="full";render()}
buttons("boards").forEach((t,i)=>t.onclick=()=>{b=i;start()});
buttons("teachers").forEach((t,i)=>t.onclick=()=>start(i));
$("run").onchange=()=>{pos=0;render()};
$("prev").onclick=()=>{pos--;render()};$("next").onclick=()=>{pos++;render()};$("reset").onclick=()=>start();
document.onkeydown=e=>{if(e.target.tagName==="SELECT"||e.altKey||e.metaKey||e.ctrlKey)return;
if(e.key==="ArrowRight")$("next").click();else if(e.key==="ArrowLeft")$("prev").click();else if(e.key.toLowerCase()==="r")start();else return;e.preventDefault()};
render();
</script></html>"""
if __name__ == "__main__":
    (out.parent / "Beyond.html").write_text(
        doc.replace(
            "RAW_RECEIPTS", json.dumps(read("examples.json"), separators=(",", ":"))
        )
    )

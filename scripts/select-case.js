// Build an offline, executable example using only earlier open positions.
const fs=require("node:fs");
const read=x=>fs.readFileSync(x,"utf8").trim();
const rows=x=>read(x).split("\n").slice(1).map(l=>l.split(" "));
const base=read("scripts/direct-board.js");
function engine(bank){
 const {templates,weights,old,now,margin,carry,params}=bank;
 const cache=new Map();
 function decision(b,owner,mode){
  const key=b.join("");
  if(!cache.has(key)){
   const legal=moves(b), votes=Array(5).fill(0), scores=Array(5).fill(-Infinity);
   const active=new Set(), features={};
   for(const x of legal){
    const y=Math.floor(landing(b,x)/7);
    const total=[0,0,0,0,0];const f=[];
    for(let side=0;side<2;side++){
     outer:for(let i=0;i<templates.length;i++){
      for(const [dy,dx,mask] of templates[i]){
       const a=x+dx,h=y+dy;
       let v=a<0||a>6||h<0||h>5?8:b[7*h+a];
       if(side&&(v===2||v===4))v=6-v;
       if(!(v&mask))continue outer;
      }
      if(!side){
       active.add(i);
       for(let k=0;k<5;k++)total[k]+=weights[k][i]||0;
      }
      f.push(32+2*i+side);
     }
    }
    for(let k=0;k<5;k++)if(total[k]>scores[k]){scores[k]=total[k];votes[k]=x}
    features[x]=f;
   }
   const ply=b.filter(x=>x!==1).length;
   const route=tree=>{
    while(Array.isArray(tree)){
     const [i,y,n]=tree;
     tree=(i<43?ply>=i:active.has(i-43))?y:n;
    }
    return tree
   };
   const candidates=[];
   for(const x of legal){
    const mask=votes.reduce((v,m,k)=>m===x?v|(1<<k):v,0);
    if(mask)candidates.push([x,mask,features[x].reduce((a,i)=>a+params[i],params[mask])]);
   }
   cache.set(key,{votes,candidates,anchor:route(old),latest:route(now)});
  }
  const {votes,candidates,anchor,latest}=cache.get(key);
  if(mode!==7){
   const k=mode===5?anchor:mode===6?latest:mode;
   return {k,x:votes[k],votes}
  }
  let best=-Infinity,result;
  for(const [x,mask,value] of candidates){
   const keep=!!(mask&(1<<owner)),supported=!!(mask&(1<<anchor));
   const score=value+(supported?margin:0)+(keep?carry:0);
   if(score>best||score===best&&supported){
    best=score; result={x,k:keep?owner:supported?anchor:votes.indexOf(x),votes}
   }
  }
  return result
 }
 function verify(root,mode){
  let calls=0;
  function go(b,last,path){
   if(++calls>5000000)throw Error("Proof budget exhausted");
   const {x,k}=decision(b,last,mode),[t,z]=play(b,x,2),p=path+(x+1);
   if(z)return z===2?"":p;
   for(const a of moves(t)){
    const [u,end]=play(t,a,4),q=p+(a+1),ref=end?q:go(u,k,q);
    if(ref)return ref;
   }
   return ""
  }
  const fail=go(root,5,"");return {fail,calls}
 }
 return {decision,verify}
}
const source=base+"\n"+engine.toString();
const create=Function(source+";return engine")();
function player(seed){
 const original=g=>read("results/specialise/players/teacher-"+seed+"-"+g+".zero");
 function rule(g){
  const tokens=original(g).split("\n")[0].split(" ").slice(2);
  function parse(){
   const t=tokens.shift(),i=Number(t.slice(1));
   return t[0]==="s"?[i,parse(),parse()]:i
  }
  return parse()
 }
 const [text,...hist]=original(500).split("prior ");
 const terms=text.trim().split("\n").slice(1).map(x=>x.split(" "));
 const templates=terms.map(a=>a.slice(3).map(t=>t.split(",").map(Number)));
 const weights=hist.map(s=>s.trim().split(" ").map(Number));
 weights.push(terms.map(a=>Number(a[1])));
 const [head,col]=read("results/select/rules/"+seed+"-500-guard.txt").split("\n");
 const [margin,carry]=head.split(" ").slice(1).map(Number);
 return {templates,weights,old:rule(100),now:rule(500),params:col.split(" ").map(Number),margin,carry}
}
const roots=rows("results/repair/roots.txt");
const found=[],banks={};
for(const [s,g,i,mask,free] of rows("results/specialise/ceiling.txt")){
 if(g!=="500"||mask!=="0"||free!=="1")continue;
 const [panel,no,a,b]=roots[+i];
 const board=Array.from({length:42},(_,j)=>{
  const bit=1n<<BigInt(j+Math.floor(j/7));return bit&BigInt(a)?2:bit&BigInt(b)?4:1
 });
 const model=banks[s]??=player(s), lab=create(model);
 const win=lab.verify(board,7);
 if(win.fail)continue;
 const proof=Array.from({length:8},(_,k)=>lab.verify(board,k));
 if(!proof.slice(0,5).every(p=>p.fail))throw Error("Union mismatch");
 found.push({s,board,label:"Seed "+s+" · "+panel+no,proof})
}
found.sort((a,b)=>b.proof.filter(p=>p.fail).length-a.proof.filter(p=>p.fail).length||a.proof[7].calls-b.proof[7].calls);
console.log(found.map(f=>[f.label,f.proof.map(p=>p.fail||"win"),f.proof[7].calls]));
if(!found.length)throw Error("No examples");
const data=JSON.stringify([Object.fromEntries(found.map(f=>[f.s,banks[f.s]])),found]);
const path="scripts/select-case.html";
if(fs.existsSync(path))fs.writeFileSync("results/select/case.html",read(path).replace("ENGINE",()=>source).replace("EXAMPLES",()=>data));

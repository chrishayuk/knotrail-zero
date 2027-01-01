// No npm dependencies. Test using a recent Node with WebAssembly and ES modules.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {initial,createEngine,players} from './v1/othello.js'
import {verify,edges} from './v1/verify.js'
const read=file=>readFileSync(new URL(file,import.meta.url))
const load=file=>JSON.parse(read(file))
const wasm=read('v1/othello.wasm')
assert.deepEqual(WebAssembly.Module.imports(new WebAssembly.Module(wasm)),[])
const engine=await createEngine(wasm)
console.log('Native vectors',verify(engine,load('v1/data/checks.json')),'rejected invalid inputs',edges(engine))
const at=path=>engine.replay([...Buffer.from(path,'hex')]).at(-1)
const d=load('evidence/panel.json')
assert.equal(d.engine,createHash('sha256').update(wasm).digest('hex'))
assert.deepEqual(d.players,players.map(x=>x.id))
const ids=['direct0','guided','leaf','champion','consensus']
const expected=load('v1/data/benchmarks.json')
const counts=ids.map(()=>0)
for(const [i,[path,flat,moves]] of d.exam.entries()){
 const p={...at(path),ply:0}
 const exact=new Map()
 for(let j=0;j<flat.length;j+=2)exact.set(flat[j],flat[j+1])
 const best=Math.max(...exact.values())
 for(const [k,player]of d.players.entries()){
   const m=engine.analyze(p,{player,seed:698000+i,simulations:100}).move
   assert.equal(m,moves[k])
   if(ids.includes(player))counts[ids.indexOf(player)]+=Number(exact.get(m)===best)
 }
}
for(const row of expected.endgames)assert.equal(counts[ids.indexOf(row.player)],row.correct)
console.log('Solved positions',d.exam.length,'across',players.length,'players')
const playAll=process.argv.includes('--full')
let games=0, verified=0
for(const [opp,rows] of Object.entries(d.games)){
 for(const [player,j,seat,z,path] of rows){
  const steps=[...Buffer.from(path,'hex')]
  const prefix=d.starts[j].length/2
  const seed=44178100+j*2+seat
  const log=engine.replay(steps)
  const s=engine.inspect(log.at(-1))
  assert(s.terminal && 1+Math.sign(s.black-s.white)*(seat?-1:1)===z)
  if(playAll||j===0){
   for(let i=prefix;i<steps.length;i++){
    const rival=i%2!==seat
    if(rival&&['edax1','edax3','net'].includes(opp))continue
    const mv=engine.analyze({...log[i],ply:i-prefix},{
     player:rival?(opp==='random'?'random':'uct'):player,
     seed:seed+(rival?9000:0),simulations:rival?Number(opp)||100:100}).move
    assert.equal(mv,steps[i],JSON.stringify({player,j,seat,opp,i}))
    verified++
   }
  }
  games++
 }
 console.log(opp,games,'transcripts and',verified,'engine decisions checked so far')
}
const q=load('v1/data/game6077.json')
const p=at(q.case.prefix)
assert.deepEqual(engine.inspect(engine.play(p,48)).legal,[49])
for(const [list,delta]of [[[48,49,56,57],-2],[[48,49,57,64,56],14]]){
 const s=engine.inspect(engine.replay(list,p).at(-1))
 assert(s.terminal && s.white-s.black===delta)
}
console.log('6077 verified')
// Find a reproducible live intervention in the runtime fit, independent
// of the recorded substitution exhibit which belongs to a different graph.
let muted=false,removed=false
for(const [index,[path]] of d.exam.entries()){
 const position=at(path)
 const opt={player:'graph',seed:698000+index}
 const full=engine.analyze(position,opt)
 const drop=engine.analyze(position,{...opt,disablePersistence:true})
 assert(!drop.inference)
 if(!removed && full.move!==drop.move){
   console.log('Live mark removal',index,full.move,drop.move)
   removed=true
 }
 if(!muted)for(const t of full.candidates.find(c=>c.move===full.move).contributions){
   const edit=engine.analyze(position,{...opt,muteTerm:t.term})
   for(const [i,x] of edit.candidates.entries()){
     const y=full.candidates[i]
     const effect=y.contributions.find(z=>z.term===t.term)?.value??0
     assert.equal(x.move,y.move)
     assert(Math.abs(x.score+effect-y.score)<1e-9)
   }
   if(edit.move!==full.move){
     muted=true
     console.log('Live intervention',index,t.term,full.move,edit.move)
     break
   }
 }
 assert.deepEqual(engine.analyze(position,opt),full)
 if(muted&&removed)break
}
assert(muted&&removed)
const [path,wdl]=d.exam[41]
assert.deepEqual(wdl,[2,1,26,1,33,-1,48,1])
const selected=at(path)
for(const [muteTerm,m] of [[0,48],[1000,33],[0,48]]){
  assert.equal(engine.analyze(selected,{player:'graph',seed:42,muteTerm}).move,m)
}
console.log('42/1024 live example A7 → B5 → A7 verified')

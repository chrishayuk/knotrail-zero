// Optional research-only check, no private archives in the runtime.
import {gunzipSync} from 'node:zlib'
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
import {createEngine,initial} from './v1/othello.js'
const read=p=>readFileSync(new URL(p,import.meta.url))
const engine=await createEngine(read('v1/othello.wasm'))
const count={},miss={},bad={}
function check(p,player,seed,ply,m){
 const a=engine.analyze({...p,ply},{player,seed,simulations:100})
 count[player]=(count[player]||0)+1
 if(m!==a.move){
  miss[player]=(miss[player]||0)+1
  bad[player]??={p,seed,ply,m,actual:a.move}
 }
}
const pilot=JSON.parse(read('evidence/panel.json'))
const exam=pilot.exam.map(([path,,v])=>[path,Object.fromEntries(['direct0','guided','leaf','champion','consensus'].map(id=>[id,v[pilot.players.indexOf(id)]]))])
for(const [i,[path,actions]] of exam.entries()){
 const p=engine.replay([...Buffer.from(path,'hex')]).at(-1)
 for(const [player,m] of Object.entries(actions))check(p,player,698000+i,0,m)
}
console.log('endgames',count,miss,bad)
const games=JSON.parse(gunzipSync(read('evidence/paths.json.gz')))
for(const [player,seed,seat,skip,path,,z] of games){
 let pos=initial()
 for(const [t,m] of Buffer.from(path,'hex').entries()){
  if(t>=skip&&t%2===seat)check(pos,player,seed,t-skip,m)
  pos=engine.play(pos,m)
 }
 const {terminal,black,white}=engine.inspect(pos)
 assert(terminal&&1+Math.sign(black-white)*(seat?-1:1)===z)
}
console.log('all',count,miss,bad)
assert.deepEqual(miss,{})

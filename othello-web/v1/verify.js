import {initial,players} from './othello.js'
export function verify(engine,tests) {
  const eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error('Mismatch '+JSON.stringify({a,b}))}
  let count=0
  for(const t of tests){
    const {pos,seed,simulations}=t, status=engine.inspect(pos)
    eq(status.legal,t.legal)
    eq(status.pass,t.move===64)
    eq(status.terminal,t.move===null)
    eq(status.black,pos.board.split('B').length-1)
    eq(status.white,pos.board.split('W').length-1)
    if(t.move!==null)eq(engine.play(pos,t.move).board,t.after)
    const visits=[]
    for(const [i,{id:player}] of players.entries()){
      const ans=engine.analyze(pos,{player,seed,simulations})
      eq(ans.move,t.moves[i])
      if(ans.simulations)visits.push(ans.candidates.map(x=>x.visits))
      if(ans.inference){
        const seen=new Set()
        for(const r of ans.inference.rounds){
          for(const j of r){
            eq(seen.has(j)||pos.board[j]==='.',false)
            for(const k of ans.inference.links.find(x=>x.cell===j)?.requires||[])eq(seen.has(k),true)
          }
          for(const j of r)seen.add(j)
        }
        eq([...seen].sort((a,b)=>a-b),ans.inference.permanent)
      }
      for(const x of [...ans.candidates,ans.judgement].filter(x=>x?.contributions)){
        if(Math.abs(x.base+x.contributions.reduce((v,c)=>v+c.value,0)-x.score)>1e-9)throw Error('Contributions do not sum')
      }
      count++
    }
    eq(visits,t.visits)
  }
  return count
}
export function edges(engine){
  let caught=0
  const s=initial()
  for(const fn of [()=>engine.play(s,64),()=>engine.play(s,0),()=>engine.play(s,27),()=>engine.play(s,-1),()=>engine.play(s,65),()=>engine.inspect({...s,board:'X'.repeat(64)}),()=>engine.inspect({...s,turn:'R'}),()=>engine.analyze(s,{player:'graph',muteTerm:9999}),()=>engine.analyze(s,{player:'uct',simulations:0}),()=>engine.analyze(s,{player:'uct',simulations:10001}),()=>engine.analyze(s,{player:'unknown'})]){
    try{fn()}catch(e){if(!(e instanceof TypeError||e instanceof RangeError))throw e;caught++}
  }
  if(caught!==11)throw Error('Expected input validation')
  const over={...s,board:'B'.repeat(63)+'.'}
  if(!engine.inspect(over).terminal||engine.analyze(over,{player:'champion'}).move!==null)throw Error('Early terminal')
  for(const {id} of players){
    const o={player:id,seed:88,simulations:30}
    const log=[];let pos=s
    for(let t=0;t<=120;t++){
      const a=engine.analyze(pos,o)
      if(a.move===null)break
      if(JSON.stringify(a)!==JSON.stringify(engine.analyze(pos,o)))throw Error('Nondeterminism')
      log.push(a.move)
      pos=engine.play(pos,a.move)
    }
    if(!engine.inspect(pos).terminal||engine.replay(log).at(-1).board!==pos.board)throw Error('Replay')
  }
  return caught
}

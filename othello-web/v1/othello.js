// Engine calls are synchronous once loaded. Use a module worker for search.
export const players = Object.freeze([
  ['random','Random',false,'Uniform legal placement from a seeded generator.'],
  ['early','Early Zero',false,'First generation of acquired local move patterns.'],
  ['persistence','Zero Persistence',false,'Uses repeated same-owner relationships and a learned local readout.'],
  ['value','Zero Direct VALUE',false,'Search-free reference. Compares its top two proposals using learned local interactions.'],
  ['guided','Zero Guided',true,'Uses Direct fit 0 as a root prior with rollout search.'],
  ['champion','Zero Champion',true,'Root guidance plus a learned leaf estimate and rollouts.'],
  ['graph','Zero V',false,'Experimental export of graph-acquired permanence and move computations.'],
  ['uct','Conventional UCT',true,'Seeded rollout tree search without a learned model.'],
  ['direct0','Direct 0',false,'Matched search-free control for Guided and Champion.'],
  ['consensus','Consolidated',false,'Three independent Direct votes, breaking ties by square index.'],
  ['leaf','Leaf evaluation',true,'Search with the learned leaf blend alone.']
].map(([id,name,search,description])=>Object.freeze({id,name,search,description})))
export function initial(){
  return {board:'.'.repeat(27)+'WB......BW'+'.'.repeat(27),turn:'B',ply:0}
}
function integer(n,max){
  if(!Number.isSafeInteger(n)||n<0||n>max) throw new RangeError('Outside the supported integer range')
  return n
}
function pack({board,turn,ply}){
  if(typeof board!=='string'||board.length!==64||/[^BW.]/.test(board)||!['B','W'].includes(turn))throw new TypeError('Invalid Othello position')
  integer(ply,0xffffffff)
  let a=0n,b=0n
  for(let i=0;i<64;i++) if(board[i]!=='.'){
    if(board[i]===turn)a|=1n<<BigInt(i)
    else b|=1n<<BigInt(i)
  }
  return [a,b]
}
export async function createEngine(source=new URL('./othello.wasm',import.meta.url)){
  if(typeof source==='string'||source instanceof URL){
    const response=await fetch(source)
    if(!response.ok)throw Error('Cannot load Othello module '+response.status)
    source=await response.arrayBuffer()
  }
  const mod=await WebAssembly.instantiate(source,{})
  const api=(mod.instance||mod).exports
  const text=new TextDecoder()
  function call(p,code,seed=0,simulations=0,drop=false,mute=0){
    const [a,b]=pack(p)
    const ptr=api.run(a,b,code,seed,p.ply,simulations,Number(drop),mute)
    const result=JSON.parse(text.decode(new Uint8Array(api.memory.buffer,ptr,api.length())))
    if(result===null)throw new RangeError('Illegal action or option')
    return result
  }
  function inspect(p){const {mine,theirs,...rest}=call(p,100);return {...rest,black:p.turn==="B"?mine:theirs,white:p.turn==="W"?mine:theirs}}
  function play(p,move){
    const board=call(p,101+integer(move,64))
    return {board:p.turn==='B'?board:board.replace(/[BW]/g,c=>c==='B'?'W':'B'),turn:p.turn==='B'?'W':'B',ply:p.ply+1}
  }
  function analyze(p,{player,seed=0,simulations=100,disablePersistence=false,muteTerm=0}){
    const id=players.findIndex(x=>x.id===player)
    if(id<0)throw new RangeError('Unknown player')
    if(typeof disablePersistence!=='boolean'||(disablePersistence&&[0,1,7,10].includes(id)))throw new RangeError('Player does not consume persistence')
    if(muteTerm!==0&&id!==6)throw new RangeError('Term intervention requires Zero V')
    if(players[id].search&&integer(simulations,10000)<1)throw new RangeError('Search requires 1 to 10000 simulations')
    return call(p,id,integer(seed,0xffffffff),players[id].search?simulations:0,disablePersistence,integer(muteTerm,65535))
  }
  function replay(moves,start=initial()){
    pack(start)
    const log=[{...start}]
    for(const m of moves) log.push(play(log[log.length-1],m))
    return log
  }
  return {inspect,play,analyze,replay}
}

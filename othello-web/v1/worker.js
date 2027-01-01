import {createEngine} from './othello.js'
const ready=createEngine()
self.onmessage=async ({data:{id,position,options}})=>{
  try{const engine=await ready;self.postMessage({id,analysis:engine.analyze(position,options)})}
  catch(e){self.postMessage({id,error:String(e)})}
}

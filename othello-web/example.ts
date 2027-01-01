// Import from an ES module and lazy-load on the Othello page only.
import {createEngine, initial, type Analysis, type Position, type Options} from './v1/othello.js'
export async function example() {
  const engine = await createEngine()
  const start = initial()
  const first = engine.analyze(start, { player: 'value' })
  const moves = first.move === null ? [] : [first.move]
  const next = engine.replay(moves, start).at(-1)!
  return { moves, next, status: engine.inspect(next) }
}
export function analyzeInWorker(position:Position,options:Options):Promise<Analysis> {
  return new Promise((resolve,reject) => {
    const worker = new Worker(new URL('./v1/worker.js',import.meta.url), { type: 'module' })
    worker.onmessage = ({data}) => {
      worker.terminate()
      if (data.error) reject(new Error(data.error))
      else resolve(data.analysis)
    }
    worker.onerror = event => {worker.terminate(); reject(event)}
    worker.postMessage({ id:1,position,options })
  })
}

# Zero Othello · browser handoff 1.0.0

**Local review only.** Othello is the second experiment. Connect Four asked what winning looks like. Here the question is what can never change. Zero learned relationships that predict whether a disc keeps its colour. The game rules, observation language, operators and iteration machinery were supplied. A mark during play is a prediction. Only the independently checked examples support statements about all continuations.

## First run

Open [standalone.html](standalone.html) directly in a modern browser. Everything needed to play and check native parity is embedded. The linked exhibits live next to it in [v1/exhibits](v1/exhibits). Choose **Try a live Zero V intervention** and toggle **Mute term 1000**. On selected endgame 42 the actual player changes A7 → B5 → A7. The independent outcomes with perfect continuation are win → loss → win. This example was selected after measurement. It demonstrates that the term changes this choice. It says nothing about its average benefit.

Alternatively serve this directory as static files on loopback and open `/v1/`. The [unbundled example](v1/index.html) shows both synchronous board operations and a worker for analysis. WebAssembly, ES modules, BigInt and workers are required. No server logic, Python, opponent services, network inference or install is required to play. The browser uses only the assets you provide.

- [Frozen players, dependency map, scientific limits and protocols](PROVENANCE.md)
- [Research publication plan and licensing](RELEASE.md)
- [TypeScript example](example.ts) and [types](v1/othello.d.ts)
- [Historical measurements](v1/data/benchmarks.json), [separate calibration](v1/data/calibration.json) and [test metrics](evidence/metrics.json)
- [Asset manifest](v1/manifest.json) and [package checksums](SHA256SUMS)

## Integration

Keep the relative paths of `othello.js`, `othello.wasm` and `worker.js` together. Serve as JavaScript and `application/wasm`. Preserve required notices. Use an immutable versioned path once approved. The model JSON is for inspection and reconstruction. The binary already contains the players. Load only on demand. Never precache these files on Connect Four. A strict CSP must permit same-origin module workers and WebAssembly compilation. The local offline file uses an inline script and a blob worker and is intended for review.

```js
import { createEngine, initial } from './v1/othello.js'
const e = await createEngine()
const start = initial()
const log = e.replay([19, 18], start)
const p = log.at(-1)
const status = e.inspect(p)
const next = e.analyze(p, { player: 'value', seed: 42 })
if (!status.terminal) console.log(e.play(p, next.move))

const worker = new Worker(new URL('./v1/worker.js', import.meta.url), { type: 'module' })
worker.onmessage = ({ data }) => {
  if (data.id === 1) console.log(data.error ?? data.analysis)
}
worker.postMessage({ id: 1, position: p, options: { player: 'champion', simulations: 100, seed: 42 } })
```

Keep a worker for a match. Increment the request ID on every change of position or settings, ignore stale responses and terminate outstanding work on unmount. A long search is synchronous inside the worker. Termination cancels it. Use the worker even when testing identical simulation counts. These are never equal-time measurements.

- `createEngine(source?)` accepts a URL, URL string, ArrayBuffer or compiled module. The default is the sibling WASM. Each instance owns its Rust state. Use the public adapter to validate inputs and copy results out of the temporary buffer.
- A position is `{board,turn,ply}`. The board is 64 characters of B, W and dot in row-major order, A1 at top left, H8 at 63. Black opens. Turn is B or W. A midgame snapshot can be passed directly. Shape validation does not prove historical reachability. Replay the prefix for that. Seeds and ply are unsigned 32-bit integers. Ply counts turns including passes and is part of randomisation. Preserve it in saves along with moves, options and version.
- `inspect` returns counts, legal placements, pass and terminal. A pass is mandatory when only the other player has a move. `play(p,64)` passes. Passing is illegal at the end, including an early end with empties. Scores use actual black and white disc counts. `replay(moves,start?)` returns all positions including the start and rejects illegal actions. Board calls leave the input unchanged.
- `analyze(position,options)` returns the chosen index, 64 for pass or null for terminal. At pass or terminal there is no decision analysis. Seed defaults to 0. Search budgets are integers 1–10,000, default 100. Other players always spend zero simulations. Unsupported interventions and invalid inputs throw. The worker converts errors to `{id,error}`.
- Candidate scores are model-specific. VALUE and Direct 0 expose proposal scores and a separate judgement over the top two. If the judgement score exceeds the cut, the second proposal wins. The base and listed contributions sum to their own stage's score. A term index is scoped to the player and stage. Consensus exposes votes. Search exposes visits and mean reward from the mover's perspective where visited. The first expansion can leave the visit total below the budget. Missing fields should be hidden. No score is a calibrated win probability.
- `inference.rounds` contains newly marked occupied cells in synchronous order. The older IV programme lists occupied starting sites first. `links[].requires` lists earlier neighbours whose individual removal prevents that addition at that round. This local intervention can miss joint or redundant support. A blank list does not establish independence. `disablePersistence:true` removes the marks supplied to the consumer, including starting sites in IV. `muteTerm` on Zero V zeros one term's score while retaining activations for descendants. Omit or set to 0 to restore. Neither intervention writes a model.

## Reproduce without the private checkout

From the unpacked directory use recent Node (tested 26.7), Python 3.12 standard library with assertions enabled and optionally Rust. All paths below stay local. The longer checks are independent and can be run one at a time.

```sh
shasum -a 256 -c SHA256SUMS
node verify.mjs
python3 challenge.py
python3 scale.py
python3 witness.py
python3 history.py
python3 score.py --solve
node archive.mjs
node verify.mjs --full
```

The short Node test checks native vectors, bad inputs, full-game determinism, the whole endgame panel, game 6077, live term removal and a subset of seeded decisions. It replays all calibration transcripts. Full mode regenerates all in-package decisions, including conventional opponents. External decisions are legal recorded inputs. The Python checks independently verify both intervention trees and permanence labels, 12 variable-size examples, five non-additivity witnesses, historic results and every calibration ending. Archive mode additionally regenerates the entrant choices on 7,200 historical games and five endgame arms. Do not run checks with assertions disabled.

To reconstruct from the seven exported files install the wasm32-unknown-unknown standard library for Rust 1.98.0 and Clippy. No Cargo downloads or other repositories are involved. The pinned native compiler was rustc 1.98.0 on Apple silicon. Byte equality can be toolchain-specific. Work on a copy when changing the build.

```sh
python3 build.py --check --verify
python3 parity.py
python3 browsers.py chromium webkit
python3 ui.py
```

The optional browser checks use Python Playwright 1.51 and its local browsers, with installed Chrome preferred on macOS. The rebuild creates a native executable under local/ and verifies the binary. Omit --verify only to intentionally replace the WASM. parity.py regenerates checks.json and the larger scratch vectors. Regenerate the bundled file with standalone.py if the adapter, WASM, example or vectors change. Run the checksums on pristine files. Browser review here covered Chromium and WebKit. Firefox failed to launch in the test environment and remains an outstanding compatibility check.

// Browser and Node, callable from a worker. No model fetches or mutable game state.
const roles = ["direct", "guided", "champion", "filter"];
export async function createPlayer(bytes) {
  const mod = await WebAssembly.compile(bytes);
  const wasi = {};
  for (const item of WebAssembly.Module.imports(mod)) {
    if (item.module !== "wasi_snapshot_preview1" || item.kind !== "function")
      throw new Error("Unexpected WebAssembly dependency");
    // No host services required in fixed-budget play. Fail closed on any call.
    wasi[item.name] = () => { throw new Error("Unexpected WASI call: " + item.name); };
  }
  const instance = await WebAssembly.instantiate(mod, {wasi_snapshot_preview1: wasi});
  return (role, moves, simulations = ["guided","champion"].includes(role) ? 100 : 0) => {
    const id = roles.indexOf(role);
    if (id < 0 || typeof moves !== "string" || !/^[0-6]{0,41}$/.test(moves) ||
        !Number.isInteger(simulations) || simulations < 0 || simulations > 10000)
      throw new TypeError("Invalid role, move sequence or budget");
    const words = Array(6).fill(0);
    for (let i = 0; i < moves.length; i++)
      words[Math.floor(i / 7)] |= Number(moves[i]) << (3 * (i % 7));
    const column = instance.exports.choose(id, simulations, moves.length, ...words);
    if (column < 0) throw new RangeError("Illegal or terminal position, or unsupported budget");
    return column;
  };
}

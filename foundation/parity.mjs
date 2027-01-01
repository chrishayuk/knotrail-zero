import fs from 'node:fs';
import assert from 'node:assert/strict';
const {instance:{exports: api}} = await WebAssembly.instantiate(fs.readFileSync(process.argv[2]));
for (const [q, move, simulations] of JSON.parse(fs.readFileSync(0, 'utf8'))) {
    const [a,b,...rest] = q.split(" ");
    const ptr = api.run(BigInt(a), BigInt(b), ...rest.map(Number));
    const record = JSON.parse(Buffer.from(api.memory.buffer,ptr,api.length()).toString());
    assert.equal(record.move, move);
    assert.equal(record.simulations, simulations);
}

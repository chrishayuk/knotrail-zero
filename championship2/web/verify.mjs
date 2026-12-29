import { readFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import assert from "node:assert/strict";
import { createPlayer } from "./zero-iii.mjs";

const path = "results/championship2/";
const choose = await createPlayer(readFileSync(path + "zero-iii.wasm"));
const panel = readFileSync(path + "openings.txt","utf8").trim().split("\n");
const root = "13402631126055463";
const earlier = "433022";
for(let i=0;i<earlier.length;i+=2)
  assert.equal(choose("filter", root+earlier.slice(0,i)), Number(earlier[i]));
const replies = [..."4444244"];
for (const role of ["direct","guided","champion"]) {
  assert.equal(choose(role,root),3);
  for (const [i,a] of replies.entries())
    assert.equal(choose(role, root+"3"+i), role !== "direct" && i === 0 ? 2 : Number(a));
}
for (const args of [["absent",""], ["guided","",0], ["direct","",1],
  ["direct","7"], ["direct","0000000"], ["guided","0101010"], ["champion","",10001]])
  assert.throws(()=>choose(...args));

const positions=["",root,"21531466406041501506",...panel];
for(const role of ["direct","guided","champion","filter"]){
  const run=spawnSync("championship2/target/release/zero-iii",[role],
    {input:positions.join("\n")+"\n",encoding:"utf8"});
  assert.equal(run.status,0);
  const native=run.stdout.trim().split("\n").map(line=>Number(line.split(" ")[0]));
  const wasm=positions.map(line=>choose(role,line));
  assert.deepEqual(wasm,native);
  console.log(role,positions.length,"native matches");
}

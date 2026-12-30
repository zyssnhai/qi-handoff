/** No host dependencies. This is an executable example, not a change to any service. */
import assert from 'node:assert/strict';
import {methodProbe} from './src/method-probe.mjs';

// A row means [manual sheets, total blank sheets, machine-only blanks, independent manual reading].
const rows=[[0,0,0,0],[1,1,0,1],[0,1,1,0],[1,2,1,1]];
const trace=(label,seen,costs=[1,-1,-1],budget=0)=>{
  const r=methodProbe({rows,costs,seen,budget});
  console.log(label,JSON.stringify({status:r.status??r.code,next:r.nextProbe,method:r.method,fixed:r.fixed,worst:r.worstCost}));
  return r;
};
const book=[[1,1]];
assert.equal(trace("成品中有一张白页，尚无独立依据",book).status,"indistinguishable");
assert.equal(trace("可以独立试机，但还差一张纸",book,[1,1,-1]).status,"budget");
assert.equal(trace("可再用一张纸，建议试机",book,[1,1,-1],1).nextProbe,2);
assert.deepEqual(trace("试机没有自动加白页，应手动加一张",[...book,[2,0]]).method,[1]);
assert.deepEqual(trace("撤回试机依据，成品仍在",book).fixed,[null]);
assert.deepEqual(trace("另一份独立记录表明当时没有手动补白",[...book,[3,0]]).method,[0]);
assert.equal(trace("同时给出互相矛盾的材料",[...book,[2,0],[3,0]]).code,"method_probe.conflict");

// There are two pairs of shuttles. A label shows the position of the blue/white pair.
// A pull on the first shuttle of a pair shows its actual colour, including orientation.
const loom=[];
for(const pair of [0,1])for(const left of [0,1])for(const right of [0,1]){
  const blue=pair*2+(pair?right:left);
  loom.push([blue,blue^1,pair,pair*2+left,(1-pair)*2+right]);
}
const start={rows:loom,costs:[1,2,2],budget:3};
const choice=methodProbe(start);
assert.deepEqual([choice.nextProbe,choice.worstCost],[1,3]);
for(const row of loom){
  const seen=[[1,row[2]]];
  const next=methodProbe({...start,seen,budget:2});
  assert.equal(next.nextProbe,2+row[2]);
  const stop=methodProbe({...start,seen:[...seen,[next.nextProbe,row[1+next.nextProbe]]],budget:0});
  assert.deepEqual(stop.method,row.slice(0,2));
}
console.log("四色织机的 8 种装法均通过。只查色标和目标组的一根线，最坏花费 3。");

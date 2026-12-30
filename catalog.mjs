// Publicly constructed score sheets, no choice of a true instrument here.
import assert from 'node:assert/strict';
import bridge from './sources/bridge.cjs';
const original=bridge.demo();
const digit=(s,b)=>[...s].map((x,t)=>{
  const i=t%16,base=t-i-16;
  const j=base+((b[0]+b[1]*i+16)%16);
  return '210'[Number(x)+(j<0?0:Number(s[j]))];
}).join('');
const rules=[[0,1],[15,-1],[4,1],[11,-1]];
const pattern=(length,ones)=>Array.from({length},(_,i)=>ones.includes(i+1)?1:0).join('');

function sheet(options, count, questions){
  const models=rules.slice(0,count);
  const endings=models.map(r=>options.map(o=>digit(o.word,r).slice(-2)));
  const recordings=models.map(r=>questions.map(s=>digit(s,r)));
  for(let i=0;i<2;i++){
    assert.deepEqual(endings[i],options.map(o=>bridge.play(o.word,!!i).slice(-2)));
    assert.deepEqual(recordings[i],questions.map(s=>bridge.play(s,!!i)));
  }
  return {edits:options.map(o=>o.change),endings,recordings,questions,costs:[0,1,3]};
}
const old=sheet(bridge.options(),2,['0'.repeat(16),original.试问,pattern(17,[1])]);

// New score. Each of four instruments reads two different keys of the preceding page.
// The last two keys can be left alone on the shifted pair and changed together on the other pair.
const positions=[17,18,19,20,29,30,31,32,47,48];
const fresh=pattern(48,[1,4,8,11,19,20,24,29,30,34,35,43]);
const choices=[[]];
for(const i of positions)choices.push([i]);
for(const i of positions)for(const j of positions)if(i<j)choices.push([i,j]);
const options=choices.map(change=>({change,word:[...fresh].map((x,i)=>change.includes(i+1)?1-x:x).join('')}));
const four=sheet(options,4,[pattern(16,[1,6]),pattern(17,[5,12]),pattern(17,[12,16])]);
assert.equal(four.edits.length,56);
const reference=bridge.options().find(o=>String(o.change)==='17,48').word;
const outsider=Array.from({length:16},(_,i)=>[i,1]).find(r=>digit(reference,r).slice(-2)!=='11');
assert(outsider);
console.log(JSON.stringify({old,four,outsider:{offset:outsider[0],actual:digit(reference,outsider).slice(-2)}}));

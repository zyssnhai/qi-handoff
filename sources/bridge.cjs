'use strict';
// 离线合成示范。候选解释提供的可行性不是任何人的授权。无存储、无网络、无真实动作。
// solve 接受每个解释对同一串选项的预测。未定格用 null，不作赞成票或否决票。
function solve(tables,goal){
  if(!Array.isArray(tables)||!tables.length||!Array.isArray(tables[0])||!tables[0].length||
    !tables.every(a=>Array.isArray(a)&&a.length===tables[0].length&&a.every(v=>v===null||typeof v==='string'))||
    typeof goal!=='string')throw TypeError('请输入对齐的预测表与目标');
  const supports=tables.map(t=>t.flatMap((y,i)=>y===goal?[i]:[]));
  const common=supports[0].filter(i=>supports.every(q=>q.includes(i)));
  const open=tables[0].flatMap((_,i)=>tables.some(t=>t[i]==null)&&tables.every(t=>t[i]===goal||t[i]==null)?[i]:[]);
  return {supports,first:supports.map(a=>a[0]??null),common,open,
    state:common.length?'有共同方案':open.length?'依据尚缺':supports.every(s=>s.length)?'各有解，需分清':'至少一种解释下无解'};
}
// 只取正式卷 P5_0001 的两条规则。此处已知这对的页宽和音表，未知顺序。
function play(word,backward){
  if(typeof word!=='string'||!/^[01]{1,48}$/.test(word))throw TypeError('按键应为一至四十八个 0 或 1');
  return [...word].map((x,t)=>{
    const start=t-t%16;
    const j=start-16+(backward?15-t%16:t%16);
    return '210'[Number(x)+(j<0?0:Number(word[j]))];
  }).join('');
}
const score='101010001111010011111110000100101101111010100100';
function options(){
  const positions=[1,17,25,43,46,47,48],edits=[[]];
  for(const i of positions)edits.push([i]);
  for(const i of positions)for(const j of positions)if(i<j)edits.push([i,j]);
  return edits.map(change=>({change,word:[...score].map((x,t)=>change.includes(t+1)?1-x:x).join('')}));
}
function demo(){
  const assert=require('node:assert/strict'),all=options();
  assert.equal(score.length,48);assert.equal(new Set(all.map(a=>a.word)).size,29);
  // 穷尽十六键。短句是它们的前缀，亦必相同。
  for(let x=0;x<65536;x++){
    const s=x.toString(2).padStart(16,'0');
    assert.equal(play(s,false),play(s,true));
  }
  const check='0'.repeat(15)+'10',heard=[play(check,false),play(check,true)];
  assert.notEqual(heard[0][16],heard[1][16]);
  const tables=[false,true].map(b=>all.map(a=>play(a.word,b).slice(-2)));
  const edit=i=>i==null?null:all[i].change;
  const trials=['11','01','22'].map(goal=>{
    const t=solve(tables,goal);
    return {goal,first:t.first.map(edit),all:t.supports.map(a=>a.map(edit)),common:t.common.map(edit),state:t.state};
  });
  assert.deepEqual(trials[0].first,[[48],[]]);
  assert.deepEqual(trials[0].common[0],[17,48]);
  assert.deepEqual(trials[1].first,[[47,48],[47]]);
  assert.equal(trials[1].state,'各有解，需分清');
  assert.equal(trials[2].state,'至少一种解释下无解');
  assert.equal(solve([['11'],[null]],'11').state,'依据尚缺');
  assert.deepEqual(solve([['11'],['11'],['22']],'11').common,[]);
  // 同一目标。加入试问的真答音后，两种回答分别只保留自己的那条解释。
  for(let k=0;k<2;k++){
    const allowed=tables.filter((_,i)=>heard[i]===heard[k]);
    assert.equal(allowed.length,1);
    assert.notEqual(solve(allowed,'01').common.length,0);
  }
  return {初始同音串数:65536,试问:check,试答:heard,可改位置从一数:all.slice(1,8).flatMap(a=>a.change),结尾:trials};
}
module.exports={solve,play,options,score,demo};
if(require.main===module)console.log(JSON.stringify(demo(),null,2));

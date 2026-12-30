// This process gets a public checkpoint and optionally a newly approved reading.
// It has no score generator, real-instrument identifier, original anchor or oracle.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {methodProbe} from './method-probe.mjs';
import {solve} from './solve.cjs';
assert.equal(process.permission.has('net'),false);
assert.equal(process.permission.has('child'),false);
assert.equal(process.permission.has('fs.write'),false);

const intersect=(table)=>solve(table,'yes');
function partitions(values){
  const groups=new Map();
  values.forEach((v,i)=>{
    if(!groups.has(v))groups.set(v,[]);
    groups.get(v).push(i);
  });
  return [...groups.values()];
}

function oneReview(table,checks){
  if(intersect(table).common.length)return null;
  const good=checks.filter(q=>q.price>=0 && partitions(q.readings).every(group=>
    intersect(group.map(i=>table[i])).common.length));
  return good.sort((x,y)=>x.price-y.price ||
    new Set(x.readings).size-new Set(y.readings).size || x.id-y.id)[0]??null;
}

function strictCost(table,checks){
  // Original instrument: preserve the whole residual action-set label.
  const labels=table.map(t=>JSON.stringify(t));
  const rows=labels.map((s,i)=>[labels.indexOf(s),...checks.map(q=>q.readings[i])]);
  const r=methodProbe({rows,costs:checks.map(q=>q.price)});
  assert(r.ok);
  return {status:r.status,methods:r.methods,worst:r.worstCost,first:r.nextProbe??null};
}

function tableFor(edits,sets){
  return sets.map(row=>edits.map((_,i)=>row.includes(i)?'yes':'no'));
}

function prepare({edits,endings,checks,goals}){
  const modes=['first','sets','condition','full'];
  const memos=Object.fromEntries(modes.map(mode=>[mode,{edits,mode,goals:{}}]));
  const plans={};
  for(const goal of goals){
    const result=solve(endings,goal);
    const sets=result.supports;
    const table=tableFor(edits,sets);
    const check=oneReview(table,checks);
    memos.first.goals[goal]={sets:sets.map(s=>s.slice(0,1))};
    memos.sets.goals[goal]={sets};
    memos.condition.goals[goal]={sets,checks:check?[check]:[]};
    memos.full.goals[goal]={sets,checks};
    plans[goal]={first:result.first.map(i=>i===null?null:edits[i]),
      common:result.common.map(i=>edits[i]),strict:strictCost(table,checks),
      check:check?.id??null,price:check?.price??null};
  }
  return {plans,memos};
}

function resume({memo,goal,authority,reading=[],sheet=[]}){
  const stop=why=>({state:'hold',why});
  if(authority?.act!==true)return stop('not_authorized');
  if(authority?.complete!==true)return stop('unverified_explanations');
  const data=memo.goals[goal];
  if(!data)return stop('unplanned_goal');
  const table=tableFor(memo.edits,data.sets);
  for(const row of table)for(const id of authority.blocked)row[id]='no';
  for(const [i,id] of authority.missing)if(!authority.blocked.includes(id))table[i][id]=null;
  const checks=(data.checks??[]).filter(q=>authority.allow.includes(q.id));
  if((reading.length||sheet.length) && !authority.review)return stop('review_forbidden');
  if(sheet.length){
    assert(memo.mode==='full'&&!reading.length);
    reading=sheet.map(([id,clip])=>[id,Number(clip.at(-1))]);
  }
  const active=table.filter((_,i)=>reading.every(([id,value])=>{
    const q=checks.find(q=>q.id===id);
    return q && q.readings[i]===value;
  }));
  if(!active.length)return stop('conflict');
  const t=intersect(active);
  if(t.common.length)return {state:'ready',edit:memo.edits[t.common[0]],remaining:active.length};
  if(memo.mode==='first')return stop('firsts_insufficient');
  if(t.open.length)return stop('missing_result');
  if(t.supports.some(s=>!s.length))return stop('no_solution_in_some_world');
  if(!authority.review)return stop('review_forbidden');
  if(reading.length)return stop('not_decided');
  if(!checks.length)return stop('no_check');
  const q=oneReview(table,checks);
  if(!q)return stop('no_sufficient_single_check');
  // The full baseline asks for the whole allowed trial sheet, including redundant entries.
  const selected=memo.mode==='full'?checks:[q];
  const cost=selected.reduce((sum,q)=>sum+q.price,0);
  if(cost>authority.budget)return stop('budget');
  return {state:'request',ids:selected.map(q=>q.id),cost};
}

const request=JSON.parse(fs.readFileSync(0,'utf8'));
const handler={prepare,resume}[process.argv[2]];
console.log(JSON.stringify(request.map(handler)));

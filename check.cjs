'use strict';

const assert = require('node:assert/strict');
const desk = require('./score.js');
const original = require('./sources/bridge.cjs');
const report = require('./result.json');

assert.equal(desk.word,original.score);
assert.deepEqual(desk.options,original.options().map(o=>o.change));
assert.equal(desk.options.length,29);
for (const o of original.options()) {
  assert.equal(desk.flip(o.change),o.word);
  for (const mode of [0,1]) {
    assert.equal(desk.play(o.word,mode),original.play(o.word,Boolean(mode)));
  }
}

const expected = original.demo();
assert.equal(desk.trial,expected.试问);
for (const row of expected.结尾) {
  const decision = desk.propose(row.goal,[0,1]);
  assert.deepEqual(decision.fits,row.all);
  assert.deepEqual(decision.common,row.common);
  assert.deepEqual(decision.common,report.plans[0][row.goal].common);
}
for (const rule of [0,1]) {
  const heard = desk.play(desk.trial,rule);
  assert.equal(heard,expected.试答[rule]);
  const changed = desk.propose('01',[0,1],heard.at(-1));
  assert.deepEqual(changed.rows,[rule]);
  assert.deepEqual(changed.common[0],report.changedGoal.condition.byInstrument[rule].edit);
}
assert.equal(desk.propose('01',[0,1],'0').state,'conflict');
assert.equal(desk.propose('01',[0,1]).state,'apart');
assert.equal(desk.propose('22',[0,1]).state,'impossible');
assert.equal(desk.ending([17,48],2),report.safeguards.outsider.actual);
assert.equal(desk.propose('11',[0,1,2]).common.length,0);
console.log('29 edits x 2 rules, 3 goals, 2 readings, conflict and extra rule verified.');

'use strict';

// A second implementation for the paper score. No file access or saved state.
const scoreDesk = (() => {
  const word = '101010001111010011111110000100101101111010100100';
  const keys = [1, 17, 25, 43, 46, 47, 48];
  const options = [[], ...keys.map(k => [k])];
  for (const a of keys) for (const b of keys) if (a < b) options.push([a,b]);
  const trial = '00000000000000010';

  function flip(changes) {
    return Array.from(word, (digit,i) => changes.includes(i+1) ? 1-Number(digit) : Number(digit)).join('');
  }
  function play(input, rule) {
    const source = [
      k => k,
      k => 15-k,
      k => (k+1)%16,
    ][rule];
    if (!source) throw RangeError('Unknown rule');
    let out = '';
    for (let t=0; t<input.length; t++) {
      const old = 16*(Math.floor(t/16)-1) + source(t%16);
      out += 2-Number(input[t])-(old < 0 ? 0 : Number(input[old]));
    }
    return out;
  }
  const ending = (changes, rule) => play(flip(changes),rule).slice(-2);
  function propose(goal, candidates, reading = null) {
    const rows = candidates.filter(r => reading===null || play(trial,r).at(-1)===reading);
    if (!rows.length) return {state:'conflict', rows};
    const fits = rows.map(r => options.filter(changes => ending(changes,r)===goal));
    const common = fits[0].filter(edit => fits.every(row => row.includes(edit)));
    const state = common.length ? 'ready' : fits.some(row => !row.length) ? 'impossible' : 'apart';
    return {state,rows,fits,common};
  }
  return {keys,word,trial,options,flip,play,ending,propose};
})();
if (typeof module !== 'undefined') module.exports = scoreDesk;

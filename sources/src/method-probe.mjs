/**
 * Given a finite set of candidate methods, choose the next informative sample.
 * Values are local integer labels. No storage, randomness, model or device calls.
 * Numbering of observations is one-based at the public interface.
 */
const natural = (x, max) => Number.isInteger(x) && x >= 0 && x <= max;
const validKeys = new Set(['rows', 'costs', 'seen', 'budget']);
const fail = (code, error, hint) => ({ ok: false, code, error, hint });
const bad = (hint) => fail('method_probe.input', '候选表格式不符合约定。', hint);
const key = (a) => a.join(',');

export function methodProbe(input) {
  if (!input || typeof input !== 'object' || Array.isArray(input) ||
      Object.keys(input).some((k) => !validKeys.has(k))) return bad('只给 rows、costs、seen、budget。');
  const { rows, costs, seen = [], budget } = input;
  if (!Array.isArray(costs) || costs.length > 10 ||
      !Array.from(costs).every((v) => v === -1 || natural(v, 10000))) {
    return bad('costs 按校样次序列最多十项，每项用 0 至 10000，不能做的标为 -1。');
  }
  if (!Array.isArray(rows) || !rows.length || rows.length > 64 || !Array.isArray(rows[0])) {
    return bad('rows 每种解释一行，至少一行，最多六十四行。');
  }
  const width = rows[0].length;
  const answers = width - costs.length;
  if (answers < 1 || answers > 16 || !Array.from(rows).every(r =>
      Array.isArray(r) && r.length === width && Array.from(r).every(x => natural(x, 65535)))) {
    return bad('各行等长，前 1 至 16 格是动作，后面每格对应一项校样。用 0 到 65535 的整数编号。');
  }
  if (!Array.isArray(seen) || seen.length > 32 || !Array.from(seen).every(pair =>
      Array.isArray(pair) && pair.length === 2 && natural(pair[0], costs.length) &&
      pair[0] >= 1 && natural(pair[1], 65535))) {
    return bad('seen 写成 [[校样序号,结果编号]]，序号从 1 起，最多三十二条。');
  }
  if (budget !== undefined && !natural(budget, 100000)) {
    return bad('预算只算接下来的校样，填 0 到 100000 的整数或省略。');
  }
  const indices = rows.map((_, i) => i);
  let live = indices;
  for (const [q, result] of seen) {
    live = live.filter(i => rows[i][answers + q - 1] === result);
    if (!live.length) {
      return { ...fail('method_probe.conflict', '没有一种解释符合全部已知结果。',
        '核对观察、条件变化和遗漏的解释。未给出动作。'), atProbe: q };
    }
  }

  const fresh = costs.map((_, j) => j).filter(j => costs[j] >= 0 && !seen.some(([q]) => q === j + 1));
  const patterns = new Map();
  const actions = new Map();
  for (const i of live) {
    const row = rows[i];
    const proposed = row.slice(0, answers);
    const id = key(proposed);
    actions.set(id, proposed);
    const readings = fresh.map(j => row[answers + j]);
    const label = key(readings);
    if (!patterns.has(label)) patterns.set(label, { readings, methods: new Map() });
    const group = patterns.get(label);
    if (!group.methods.has(id)) group.methods.set(id, i + 1);
  }
  // Two observations with the same residual SET of actions carry the same useful
  // information even if they would identify different devices. Repeats get no votes.
  const groups = Array.from(patterns.values());
  const allowedAnswers = new Map();
  const bits = groups.map((_, i) => 1n << BigInt(i));
  const partitions = fresh.map(() => new Map());
  const all = (1n << BigInt(groups.length)) - 1n;
  for (const [i, group] of groups.entries()) {
    const signature = JSON.stringify([...group.methods.keys()].sort());
    allowedAnswers.set(signature, (allowedAnswers.get(signature) ?? 0n) | bits[i]);
    for (const [j, reading] of group.readings.entries()) {
      const labels = partitions[j];
      labels.set(reading, (labels.get(reading) ?? 0n) | bits[i]);
    }
  }
  const memo = new Map();
  const leaves = Array.from(allowedAnswers.values());
  const solve = (set) => {
    if (memo.has(set)) return memo.get(set);
    // Stop once every feasible full observation would leave the same set of methods.
    if (leaves.some(mask => (mask & set) === set)) {
      const leaf = { cost: 0, index: -1, steps: 0 };
      memo.set(set, leaf);
      return leaf;
    }
    let best;
    for (const [j, labels] of partitions.entries()) {
      const price = costs[fresh[j]];
      if (best && price > best.cost) continue;
      let largestCost = 0, depth = 0, split = false, abandon = false;
      for (const mask of labels.values()) {
        const child = mask & set;
        if (!child) continue;
        if (child === set) break;
        split = true;
        const remaining = solve(child);
        largestCost = Math.max(largestCost, remaining.cost);
        depth = Math.max(depth, remaining.steps);
        if (best && price + largestCost > best.cost) { abandon = true; break; }
      }
      if (!split || abandon) continue;
      const cost = price + largestCost;
      if (!best || cost < best.cost || (cost === best.cost && depth + 1 < best.steps) ||
          (cost === best.cost && depth + 1 === best.steps && price < costs[fresh[best.index]])) {
        best = { cost, index: j, steps: depth + 1 };
      }
    }
    if (!best) throw new Error('No distinguishing partition for different complete readings');
    memo.set(set, best);
    return best;
  };

  const optimum = solve(all);
  const possible = Array.from(actions.values());
  const fixed = possible[0].map((v, j) => possible.every(a => a[j] === v) ? v : null);
  const collision = groups.find(g => g.methods.size > 1);
  const common = {
    ok: true, methods: possible.length, fixed, guaranteedUnique: !collision,
    worstCost: optimum.cost, maxStepsInPlan: optimum.steps,
    ...(collision ? { sameEvidenceRows: [...collision.methods.values()].slice(0, 2) } : {}),
  };
  if (possible.length === 1) {
    return { ...common, status: 'settled', method: fixed.slice(),
      hint: '给定解释内动作一致。只在条件仍适用时采用，换条件用新样核实。' };
  }
  if (optimum.index < 0) {
    return { ...common, status: 'indistinguishable',
      hint: '在允许的校样中已无法缩小动作范围。需要不同依据，勿把空项当成零。' };
  }
  if (budget !== undefined && budget < optimum.cost) {
    return { ...common, status: 'budget', available: budget,
      hint: '现有预算不能保证取得可分辨的全部信息。未安排操作，可只核需要的动作列。' };
  }
  const next = fresh[optimum.index];
  return { ...common, status: 'ask', nextProbe: next + 1, cost: costs[next],
    hint: collision
      ? '仍有解释在全部可用校样上同答。这一步能缩小部分分歧，无法保证唯一。'
      : '仅建议下一份校样。取得实际结果后追加到 seen，若有预算同时扣去花费。' };
}

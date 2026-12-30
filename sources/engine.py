"""Finite continuation analysis. Standalone stdin/stdout worker with no fixture access."""
from itertools import combinations
import json
import sys


def select(board, rule, a, b=None):
    """A rule is [constraints, ascending sort keys, optional postcondition]."""
    colours, times = board

    def value(tree, x):
        if type(tree) is int:
            return tree
        if isinstance(tree, str):
            return {'x': x, 'a': a, 'b': b}[tree]
        op, left, *right = tree
        u = value(left, x)
        if op == 'colour':
            return colours[u]
        if op == 'time':
            return times[u]
        if op == 'neg':
            return -u
        if op == 'abs':
            return abs(u)
        if op == 'sign':
            return (u > 0) - (u < 0)
        v = value(right[0], x)
        if op == 'eq':
            return u == v
        if op == 'ne':
            return u != v
        if op == 'lt':
            return u < v
        if op == 'minus':
            return u - v
        if op == 'plus':
            return u + v
        if op == 'run':
            return all(colours[j] == colours[u] for j in range(min(u, v), max(u, v)+1))
        raise ValueError(op)

    where, order, *post = rule
    feasible = (x for x in range(len(colours)) if all(value(t, x) for t in where))
    pick = min(feasible, key=lambda x: tuple(value(t, x) for t in order), default=None)
    return pick if pick is not None and all(value(t, pick) for t in post) else None


def worlds(board, first, b):
    return [a for a in range(len(board[0])) if select(board, first, a) == b]


def properties(board, b, a):
    """Public vocabulary. No task-dependent dispatch or hidden labels."""
    colour, time = board
    gap = abs(a-b) - 1
    return {
        'same_colour': colour[a] == colour[b],
        'colour': colour[a],
        'before': a < b,
        'earlier': time[a] < time[b],
        'adjacent': abs(a-b) == 1,
        'immediately_earlier': time[a]+1 == time[b],
        'intervening': gap,
        **{'gap_le_'+str(j): gap <= j for j in range(len(colour)-2)}
    }


def analyse(board, first, b, possible):
    """Minimum observable states, then a smallest approved exact separation if available.

    Decide what to measure before considering which of the worlds is the actual one.
    """
    options = worlds(board, first, b)
    if b is None or not options or not possible:
        raise ValueError('a reachable intermediate choice and a nonempty future are required')
    signatures = [tuple(select(board, action, a, b) for action in possible) for a in options]
    groups = len(set(signatures))
    report = dict(origins=len(options), classes=groups, lowerBits=(groups-1).bit_length(),
                  singleton=any(signatures.count(s) == 1 for s in signatures))
    if groups == 1:
        return dict(report, plan=[])
    values = [properties(board, b, a) for a in options]
    pairs = list(combinations(range(len(options)), 2))

    def split(seq):
        return sum(1 << k for k, (i, j) in enumerate(pairs) if seq[i] != seq[j])

    target = split(signatures)
    columns = {}
    for name in values[0]:
        mask = split([row[name] for row in values])
        # Reject even one extra split inside a class, including a hidden reference code.
        if mask and not mask & ~target:
            columns.setdefault(mask, name)
    for k in range(1, len(columns)+1):
        for trial in combinations(columns, k):
            coverage = 0
            for mask in trial:
                coverage |= mask
            if coverage == target:
                return dict(report, plan=[columns[m] for m in trial])
    return dict(report, plan=None)


def capture(board, first, possible, a, mode):
    """Call only after permission to perform the first action and retain this mode."""
    assert mode in ('full', 'only_b', 'minimum', 'nonunique')
    n = len(board[0])
    assert 2 <= n <= 10 and sorted(board[1]) == list(range(n)) and 0 <= a < n
    b = select(board, first, a)
    record = dict(board=board, first=first, possible=possible, b=b, mode=mode)
    if mode == 'full':
        record['full_reference'] = a
    if mode in ('minimum', 'nonunique') and b is not None:
        analysis = analyse(board, first, b, possible)
        plan = analysis['plan']
        # A per-origin veto would leak which class the actual origin belongs to.
        if plan and (mode == 'minimum' or not analysis['singleton']):
            row = properties(board, b, a)
            record['facts'] = [row[key] for key in plan]
    return record


def needs(tree, variable):
    if isinstance(tree, list):
        return any(needs(child, variable) for child in tree)
    return tree == variable


def narrow(record, grant):
    """Run before transfer. Never give revoked material to the next worker."""
    if grant in ('withdrawn', 'unconfirmed', 'forbid_b'):
        return {}
    if grant == 'forbid_a':
        return {k:record[k] for k in ('board','b') if k in record}
    if grant != 'active':
        raise ValueError('unknown grant')
    return record


def resume(record, action, grant):
    """Caller provides fresh authority separately. No response is an authorization."""
    if grant == 'unconfirmed':
        return {'state':'hold'}
    if grant in ('withdrawn', 'forbid_b'):
        return {'state':'stopped'}
    if grant == 'forbid_a' and needs(action, 'a'):
        return {'state':'stopped'}
    if grant not in ('active', 'forbid_a'):
        return {'state':'hold'}
    if 'b' in record and record['b'] is None:
        return {'state':'no_first'}
    board = record['board']
    if grant == 'forbid_a':
        if 'b' not in record:
            return {'state':'unknown'}
        possible_worlds = [(None, record['b'])]
    else:
        possible_worlds = []
        first = record['first']
        keys = []
        if 'facts' in record and 'b' in record:
            analysis = analyse(board, first, record['b'], record['possible'])
            keys = analysis['plan']
            if not keys or len(keys) != len(record['facts']):
                return {'state':'hold'}
            if record['mode'] == 'nonunique' and analysis['singleton']:
                return {'state':'hold'}
        for a in range(len(board[0])):
            if 'full_reference' in record and record['full_reference'] != a:
                continue
            b = select(board, first, a)
            if 'b' in record:
                if b != record['b']:
                    continue
                if keys and [properties(board, b, a)[k] for k in keys] != record['facts']:
                    continue
            possible_worlds.append((a,b))
    # A new instruction can use the retained facts only if every remaining world agrees.
    answers = {('no_first', None) if b is None else ('performed', select(board, action, a, b))
               for a, b in possible_worlds}
    if len(answers) != 1:
        return {'state':'unknown'}
    status, answer = answers.pop()
    if status == 'no_first':
        return {'state':status}
    return {'state':'empty'} if answer is None else {'state':'chosen','index':answer}


def packed(obj):
    return (json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()


if __name__ == '__main__':
    method = {'capture':capture, 'resume':resume}[sys.argv[1]]
    for line in sys.stdin.buffer:
        sys.stdout.buffer.write(packed(method(**json.loads(line))))

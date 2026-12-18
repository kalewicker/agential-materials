"""Synthetic E2B-023 checks outside the registered panel."""
import io
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from e2b_factorial import (Q, RULES, contrasts, matched, priorities, read, requests,
                           require, sign_test)
from e2b_schedules import pack

code = pack(247, [3, 1, 0, -1, 0, 0, 0, 0])
orders = priorities(1031)


def run(mode, data):
    return subprocess.check_output([sys.argv[1], mode], input=data, text=True)


raw = run('factorial', requests([(0, 1031, code)]))
f = io.StringIO(raw)
seen = {}
for b in (0, 1):
    trees = {}
    for rule in RULES:
        start = f.tell()
        tree = read(f, 1031, b, code, orders, rule)
        trees[rule] = tree
        matched(tree, rule, b, seen)
        if rule in ('II', 'RR'):
            anchor = run('ties', f'1031 {b} {code} {int(rule=="RR")}\n')
            require(raw[start:f.tell()] == anchor, 'anchor drift')
        for prev, pop in zip(tree, tree[1:]):
            require(pop[0][2] == max(h for _, _, h in prev), 'elite precedence')
    if not b:
        require(any(pop[o.index(0)][2] < max(h for _, _, h in pop)
                    for o, pop in zip(orders, trees['RR'])), 'unequal scores')
    else:
        require(len({tuple(p for pop in t[1:] for p, _, _ in pop)
                     for t in trees.values()}) == 4, 'four distinct parent paths')
require(not f.read(), 'extra records')
lines = raw.splitlines()
fields = lines[66].split()
fields[5] = str((int(fields[5])+1)%64)
lines[66] = ' '.join(fields)
try:
    read(io.StringIO('\n'.join(lines)), 1031, 0, code, orders, 'II')
except ValueError as exc:
    require('birth replay' in str(exc), 'wrong rejection')
else:
    raise AssertionError('accepted parent corruption')
r = contrasts(dict(II=1, RI=4, IR=2, RR=8))
require((r['elite'], r['tournament'], r['interaction'], r['single_difference']) ==
        (Q(9,2), Q(5,2), 3, 2), 'factorial contrasts')
require(sign_test([0]*32) == (1, 0) and sign_test([-1]*6+[0]*26) == (Q(1,32), 1)
        and sign_test([1]*10+[-20]) == (Q(11+1,1024), 0), 'two-sided test')

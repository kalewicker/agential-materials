"""E2B-021 preflight on a synthetic founder outside the registered streams."""
import io
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from e2b_ties import Q, contrast, key, outcome, priorities, read, require
from e2b_schedules import pack

code = pack(247, [3, 1, 0, -1, 0, 0, 0, 0])
orders = priorities(1031)
require(orders == priorities(1031) and len({tuple(x) for x in orders}) == 12 and
        all(sorted(x) == list(range(64)) for x in orders), 'permutations')


def run(mode, args):
    return subprocess.check_output([sys.argv[1], mode], input=f'1031 0 {code}{args}\n', text=True)


legacy = run('pin', '')
shuffled = run('ties', ' 1')
require(legacy == run('ties', ' 0') and shuffled == run('ties', ' 1') != legacy, 'policy modes')
a = read(io.StringIO(legacy), 1031, 0, code, None)
b = read(io.StringIO(shuffled), 1031, 0, code, orders)
require([v[1] for v in a[1]] == [v[1] for v in b[1]], 'mutation draws')
require(any(pop[order.index(0)][2] < max(x[2] for x in pop)
            for pop, order in zip(b, orders)), 'fixture needs unequal scores')
for prev, pop in zip(b, b[1:]):
    require(pop[0][2] == max(x[2] for x in prev), 'training score precedence')
lines = shuffled.splitlines()
fields = lines[64].split()
fields[5] = str((int(fields[5])+1)%64)
lines[64] = ' '.join(fields)
try:
    read(io.StringIO('\n'.join(lines)), 1031, 0, code, orders)
except ValueError as exc:
    require('birth replay' in str(exc), 'wrong rejection')
else:
    raise AssertionError('accepted parent corruption')
tree = [[(0, code, 64)]*64 for _ in range(13)]
on = code | 1 << 35
tree[11][2] = (0, on, 96)
good = {key(on)}
require(outcome(tree, good)['state'] == 'extinct', 'extinction')
tree[12][3] = (2, code, 64)
require(outcome(tree, good)['state'] == 'loss', 'loss')
tree[12][3] = (2, on, 96)
require(outcome(tree, good)['state'] == 'present', 'final presence')
r = contrast([('extinct', 'present'), ('none', 'present'), ('present', 'loss')])
require(r['gains'] == 2 and r['losses'] == 1 and r['delta_present'] == Q(1, 3), 'pairing')

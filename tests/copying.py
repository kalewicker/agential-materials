"""Synthetic paths, independent of registered searches."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from e2b_copying import Q, backward, expectation, forward, measure, require


def fixture(slots, codes):
    tree = [[(0, 10, 64)]*64 for _ in range(13)]
    p = 0
    for t, (i, c) in enumerate(zip(slots, codes), 1):
        tree[t][i] = (p, c, 64)
        p = i
    return tree


for slots, codes, expected in [
        ([0]*11+[2], [10]*12, (1, 0, 11, 0, 0, 0)),
        ([2]*12, [10]*12, (12, 0, 0, 0, 0, 0)),
        ([1, 2, 1, 2, 1, 2, 1, 1, 1, 1, 1, 2],
         [10, 10, 10, 11, 11, 10, 10, 10, 10, 10, 10, 10], (4, 2, 1, 1, 5, 1))]:
    tree = fixture(slots, codes)
    require(backward(tree, 2) == forward(tree)[0] == expected, 'ancestry')
tree = fixture([0]*11+[2], [10]*12)
v, hist = measure(tree, '1.0000000000')
require(v['long_rounds'] == 11 and hist[11] == 62, 'long prefix')
tree[5][0] = (0, 11, 64)
try:
    backward(tree, 2)
except ValueError:
    pass
else:
    raise AssertionError('accepted changed elite')
mass, rr = expectation('RR')
require(rr['depth'] == 12-Q(11, 32) and mass[11] == Q(1, 32)**11, 'uniform parents')
for rule, p in [('II', 1-Q(62, 64)**3), ('IR', Q(1, 32))]:
    mass, v = expectation(rule)
    require(v['later'] == 0 and mass[0] == (1-p)**11 and mass[11] == p, 'absorbing elites')

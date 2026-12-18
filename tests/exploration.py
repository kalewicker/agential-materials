"""Synthetic E2B-022 controls outside the archived data."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from e2b_exploration import key, masked, pack, parent_use, require, summarize, verified

parents = [1, 0]+[0]*31+[20]*31
depth, r = parent_use(parents, list(range(64)))
require(depth[:2] == [1, 0] and depth[2:] == [1]*31+[21]*31, 'elite depth')
require(r == dict(parents=2, early=31, elite=31, concentration=2*31**2, depth=682), 'shares')
try:
    parent_use(parents[:-1]+[-1], depth)
except ValueError:
    pass
else:
    raise AssertionError('accepted invalid parent')
a = pack(247, [3, 1, 0, -1, 0, 0, 0, 0])
b = a ^ (1 << 16)
c = a | (1 << 35)
require(a != b and masked(a) == masked(b) and key(a) == key(b), 'disabled variation')
require(verified(key(a)) != verified(key(c)), 'pulse behavior')
for weights in ([0]*8, [-3, 2, 0, -3, -1, 7, 2, -4], [4, -7, 1, 0, 0, -3, -1, 2]):
    verified(pack(255, weights))
r = summarize([0]*2048, [1]*64+[0]*1984, 1)
require(r['drop_min'] == 0 and r['positive'] == 1 and r['gains'] == 64, 'pairing')

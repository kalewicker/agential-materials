"""Synthetic E2B-018 state partition and readout controls."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from e2b_retention import classify, counts, keys, readouts, require
from e2b_schedules import pack

hits = [90, 90, 80, 70]
rows = [classify(indices, final, hits) for indices, final in
        [([], set()), ([0], set()), ([62], {2, 3}), ([0], {1, 2}), ([0], {0, 1})]]
require([r['state'] for r in rows] == ['none', 'absent', 'deficit', 'tie', 'winner'], 'states')
require(rows[2]['best_index'] == 2 and rows[2]['last_round'] == 2, 'best passing')
require(counts(rows, 5)['outranked'] == 2, 'partition')
try:
    classify([], {0}, hits)
except ValueError:
    pass
else:
    raise AssertionError('impossible discovery accepted')

off = pack(247, [3, 1, 0, -1, 0, 0, 0, 0])
on = off | (1 << 35)
require(keys(off)[0] == keys(off)[1] and keys(on)[0] != keys(on)[1], 'mask')
ref = dict(seed='0', stream='1', training='-1', mode='ordinary', winner_index='0',
           training_hits='90', discovery='1', first_round='1', first_index='2',
           passing='1', winner_pass='0')
pop = [(0, off, 90), (0, on, 90)] + [(0, off, 80)]*62
a, b = readouts([(ref, [keys(on)]+[keys(off)]*743, pop)], {keys(on)[0]})
require(a['state'] == 'tie' and a['best_index'] == 1 and b['state'] == 'none', 'elite')

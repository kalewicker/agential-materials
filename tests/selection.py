"""Synthetic selection decisions outside the archived streams."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from e2b_selection import decision, follow, require, verify

hits = [9, 8, 8, 1, 0]
draws = [(2, 2, 1), (2, 0, 2), (3, 3, 3)]
parents = [0, 1, 1, 0, 3]
verify(hits, draws, parents)
try:
    verify(hits, draws, [0, 1, 2, 0, 3])
except ValueError:
    pass
else:
    raise AssertionError('accepted incorrect tie-break')
_, d = decision({2}, hits, draws, parents)
require(d['result'] == 'mixed' and d['ties'] == d['strict'] == 1 and
        d['exposed'] == 2 and d['exclusion'] == 'tie', 'duplicate and mixed losses')
require(decision({4}, hits, draws, parents)[1]['result'] == 'unexposed', 'no exposure')
kids, d = decision({0}, hits, draws, parents)
require(kids == {0, 3} and d['elite'] == d['wins'] == 1, 'elite and tournament')
refs = {(1, 3): dict(children='1', extinction='', descendants='1'),
        (1, 2): dict(children='0', extinction='2', descendants='0'),
        (2, 4): dict(children='', extinction='', descendants='1')}
events, last, n = follow(refs, [hits]*3, [draws]*2, [parents]*3)
require(n == 1 and not last and len(events) == 2, 'censored birth overlaps survivor')
refs = {(1, 3): dict(children='2', extinction='', descendants='2')}
branch = [(3, 4, 4), *draws[1:]]
verify(hits, branch, [0, 1, 3, 0, 3])
events, last, n = follow(refs, [hits]*3, [draws, branch], [parents, parents, [0, 1, 3, 0, 3]])
require(n == 2 and events[0]['children'] == 2, 'branching')

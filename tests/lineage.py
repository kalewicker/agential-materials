"""Synthetic ancestry controls with no experimental inputs."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from e2b_lineage import trace, require

base = [0, 0, 0, 0]
tree = [base, base, [2, 0, 2, 1], [0, 2, 2, 3]]
empty = set()
a, roots = trace(tree, [empty, {2}, empty, {2, 3}])
require(a['outcome'] == 'present' and a['descendants'] == 4 and a['first_empty'] == 2,
        'union after rediscovery')
require(roots[0]['children'] == 2 and roots[0]['descendants'] == 3 and
        roots[0]['first_gap'] == 2 and roots[0]['recovery'] == 3, 'branching recovery')
require(roots[-1]['children'] == '' and roots[-1]['first_gap'] == '', 'censoring')
a, roots = trace(tree, [empty, {2}, {0, 2}, empty])
require(a['outcome'] == 'loss' and a['descendants'] == 3 and a['sustained_empty'] == 3
        and roots[0]['extinction'] == '', 'nested paths and elite')
a, roots = trace(tree, [empty, {3}, empty, empty])
require(a['outcome'] == 'extinct' and a['childless'] and roots[0]['extinction'] == 2,
        'immediate extinction')
a, roots = trace(tree+[base], [empty, {3}, empty, {3}, empty])
require(a['first_empty'] == 2 and a['sustained_empty'] == 4 and not roots[0]['recovery'],
        'unrelated discovery')
require(trace(tree, [empty]*4)[0]['outcome'] == 'none', 'no discovery')
try:
    trace([base, [0, 0, -1, 0]], [empty, {2}])
except ValueError:
    pass
else:
    raise AssertionError('accepted invalid parent')

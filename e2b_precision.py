"""E2B-030. Fixed-work projections from the paired E2B-029 retained outcomes."""
import argparse
import csv
import json
import math
import random
import statistics
from collections import defaultdict
from pathlib import Path

from e2b_audit import require
from e2b_generalization import csv_output, digest
from e2b_recount_029 import recount

SOURCE = Path(__file__).resolve().parent/'reports'
HASHES = {
    'blocks.csv': '232a352b1efc54466edcda58457fcccb6993641169b7daad46dd301d0548e2d7',
    'checkpoints.csv': '59772d561a4e56cfd5df99280343817e3331ceb1196c888be6f5c4bd16b723a5',
    'contrasts.csv': '5bb2c28e32d9b17270e924b3f82c9edce86e14b29b93e59ff1c78ce62eddb1e9',
    'decision.csv': '2d1dc5c4ed5943aa8d4f6c916673aea9a3c367dee4da291fd1549b89ea157f34',
    'groups.csv': '257d81aae1048fffdef66fe5da147baa37fa40a0a529ab5f8329a9f390e19f43',
    'manifest.json': '93de715340dbb7a461e579e1337d53046c7c932df49d5e3e39e295810eda84fb',
    'slots.csv': 'e06e10a3e6910cf7fefcd127a14d5d2d4cd741abda02180aa1bd0c4cbce79fc4',
}
SEEDS = range(4101, 4125)
HISTORY = 2*3*4423680
FORKS = 8*70778880
PROBES = 4*sum((count*192 + 4*280)*price for count, price in ((2560,216),(2304,240)))
TASK = FORKS+PROBES
CAP = 192*(HISTORY+2*TASK)
PANELS = range(2, (CAP//24-HISTORY)//TASK+1)
MODELS = ('shared', 'independent')
LIMIT = .05
DRAWS = 10000


def paired(rows):
    slots = {}
    for row in rows:
        if row['stage'] != 'late' or row['frozen'] != '0':
            continue
        key = int(row['seed']), row['task'], row['arm']
        require(key not in slots and row['retained'] in ('0','1'), 'invalid late slot')
        slots[key] = int(row['retained'])
    require(set(slots) == {(s,t,a) for s in SEEDS for t in 'VP' for a in 'BC'}, 'late coverage')
    pairs = []
    for s in SEEDS:
        r = dict(seed=s)
        for t in 'VP':
            r[t+'B'], r[t+'C'] = slots[s,t,'B'], slots[s,t,'C']
            r['d'+t] = r[t+'C']-r[t+'B']
        r['late'] = (r['dV']+r['dP'])/2
        pairs.append(r)
    return pairs


def inputs(directory):
    for name, sha in HASHES.items():
        require(digest(directory/('e2b-029-'+name)) == sha, 'changed evidence '+name)
    recount(directory)
    ledger = json.loads((directory/'e2b-029-manifest.json').read_text())
    require(ledger['work']==24*(HISTORY+2*FORKS) and ledger['diagnostics']==48*PROBES
            and CAP==549462343680, 'modeled ledger')
    with (directory/'e2b-029-slots.csv').open() as f:
        pairs = paired(csv.DictReader(f))
    with (directory/'e2b-029-blocks.csv').open() as f:
        require([(int(r['seed']),float(r['late'])) for r in csv.DictReader(f)] ==
                [(r['seed'],r['late']) for r in pairs], 'paired late scores')
    return pairs


def moments(sample):
    # Keep the centered sums integral until division, including zero-variance draws.
    x, y = zip(*sample)
    n = len(x)
    xx = n*sum(a*a for a in x)-sum(x)**2
    yy = n*sum(b*b for b in y)-sum(y)**2
    xy = n*sum(a*b for a,b in sample)-sum(x)*sum(y)
    den = n*(n-1)
    v = (xx+yy)/(2*den)
    c = xy/den
    return dict(var_V=xx/den, var_P=yy/den, v=v, c=c,
                relative=2*xy/(xx+yy) if xx+yy else None,
                share=2*xy/(xx+yy+2*xy) if xx+yy+2*xy else None)


def plan(k):
    cost = HISTORY+k*TASK
    n, unused = divmod(CAP, cost)
    return n, unused


def widths(v, c, k):
    n, _ = plan(k)
    added_pairs = k*(k-1)//2 - 1
    total = k*v + 2*c
    return {model: 1.96*math.sqrt((total + 2*added_pairs*g)/(n*k*k))
            for model,g in zip(MODELS, (max(c,0), 0))}


def thresholds(v, c, k):
    if k==2:
        return None, None
    n, _ = plan(k)
    allowed = n*k*k*(LIMIT/1.96)**2
    return ((allowed-2*(v+c))/(k-2), (allowed-k*v-2*c)/(k*(k-1)-2))


def interval(values):
    ordered = sorted(x for x in values if x is not None)
    n = len(ordered)
    if not n:
        return None, None
    return ordered[math.ceil(n/40)-1], ordered[math.ceil(39*n/40)-1]


def best(grid, model):
    return min((values[model], k) for k,values in grid.items() if k>2)


def decision(shared, independent):
    if 0 < shared <= LIMIT:
        return 'fresh_task_check'
    if 0 < independent <= LIMIT:
        return 'require_low_covariance'
    return 'pause'


def analyze(sample):
    point = moments(sample)
    v, c = point['v'], point['c']
    require(math.isclose((v+c)/2, statistics.variance((a+b)/2 for a,b in sample)),
            'mean variance decomposition')
    grid = {k: widths(v,c,k) for k in PANELS}
    samples = defaultdict(list)
    rng = random.Random(30030)
    for _ in range(DRAWS):
        draw = moments(rng.choices(sample, k=len(sample)))
        for name, value in draw.items():
            samples[name].append(value)
        projected = {k: widths(draw['v'], draw['c'], k) for k in PANELS}
        for model in MODELS:
            for k in PANELS:
                samples[model,k].append(projected[k][model])
            samples[model].append(best(projected, model)[0])
    drops = [moments(sample[:i]+sample[i+1:]) for i in range(len(sample))]
    estimates = []
    for name, value in point.items():
        lo, hi = interval(samples[name])
        leave = [d[name] for d in drops if d[name] is not None]
        estimates.append(dict(metric=name, estimate=value, lower=lo, upper=hi,
                              undefined=samples[name].count(None),
                              drop_min=min(leave,default=None), drop_max=max(leave,default=None)))
    panels = []
    for k in PANELS:
        n, unused = plan(k)
        var_limit, cov_limit = thresholds(v,c,k)
        row = dict(tasks=k, blocks=n, selection=n*(HISTORY+k*FORKS), diagnostics=n*k*PROBES,
                   unused=unused, max_new_variance=var_limit, max_new_covariance=cov_limit)
        for model in MODELS:
            row[model] = grid[k][model]
            row[model+'_lower'], row[model+'_upper'] = interval(samples[model,k])
        panels.append(row)
    result = dict(cap=CAP, baseline=grid[2]['shared'], limit=LIMIT,
                  independent_floor=1.96*math.sqrt(v*TASK/CAP) if c>=0 else None)
    for model in MODELS:
        width, k = best(grid, model)
        result[model+'_tasks'] = k
        result[model+'_minimum'] = width
        result[model+'_lower'], result[model+'_upper'] = interval(samples[model])
    result['action'] = decision(result['shared_minimum'],result['independent_minimum'])
    return estimates, panels, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    dst = parser.parse_args().destination
    dst.mkdir()
    pairs = inputs(SOURCE)
    estimates, panels, result = analyze([(r['dV'],r['dP']) for r in pairs])
    with (SOURCE/'e2b-029-decision.csv').open() as f:
        baseline = float(next(csv.DictReader(f))['projected_half_width'])
    require(math.isclose(result['baseline'], baseline, rel_tol=1e-12), '029 precision')
    for name, data in [('pairs',pairs), ('moments',estimates), ('panels',panels),
                       ('decision',[result])]:
        csv_output(dst/(name+'.csv'), data)
    print(result)


if __name__ == '__main__':
    main()

"""Reconstruct the E2B-030 projections directly from 029 checkpoint counts."""
import csv
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

SOURCE = Path(__file__).resolve().parent/'reports'


def check(ok, message):
    if not ok:
        raise ValueError(message)


def equal(actual, expected):
    if expected is None:
        check(actual=='', 'undefined value')
    else:
        check(math.isclose(float(actual),expected,rel_tol=1e-11,abs_tol=1e-13),
              f'{actual} differs from {expected}')


def reconstruct():
    tracks = defaultdict(list)
    with (SOURCE/'e2b-029-checkpoints.csv').open() as f:
        for row in csv.DictReader(f):
            if row['stage']=='late' and row['frozen']=='0':
                tracks[int(row['seed']),row['arm'],row['task']].append(row)
    check(len(tracks)==96, 'missing checkpoint track')
    for key, path in tracks.items():
        end = 40 if key[1]=='B' else 36
        check([int(r['generation']) for r in path]==[1,end//2,end*3//4,end], 'checkpoints')
        cells = [[int(r['cell'+str(j)]) for j in range(6)] for r in path]
        eligible = sum(cells[0])/192 <= .60 and path[0]['code']!=path[1]['code']
        anchors = all(int(r[k])/32 >= .8 for r in path for k in ('maintain','repair'))
        passed = all(min(values)/32 >= .8 for values in cells[1:])
        tracks[key] = int(eligible and passed and anchors)
    return tracks


def components(sample):
    # Var(X +/- Y) gives both moments without computing a covariance directly.
    n = len(sample)
    def centered(xs):
        return n*sum(x*x for x in xs)-sum(xs)**2
    plus = centered([a+b for a,b in sample])
    minus = centered([a-b for a,b in sample])
    scale = n*(n-1)
    return dict(var_V=centered([a for a,b in sample])/scale,
                var_P=centered([b for a,b in sample])/scale,
                v=(plus+minus)/(4*scale), c=(plus-minus)/(4*scale),
                relative=(plus-minus)/(plus+minus) if plus+minus else None,
                share=(plus-minus)/(2*plus) if plus else None)


def recount(dst):
    def read(name):
        path = dst/(('e2b-030-' if (dst/'e2b-030-pairs.csv').exists() else '')+name+'.csv')
        with path.open() as f:
            return list(csv.DictReader(f))

    tracks = reconstruct()
    pairs = read('pairs')
    check([int(r['seed']) for r in pairs]==list(range(4101,4125)), 'seed panel')
    sample = []
    for row in pairs:
        for task in 'VP':
            for arm in 'BC':
                equal(row[task+arm], tracks[int(row['seed']),arm,task])
            equal(row['d'+task], int(row[task+'C'])-int(row[task+'B']))
        sample.append((int(row['dV']),int(row['dP'])))
        equal(row['late'], sum(sample[-1])/2)

    ledger = read('panels')
    check([int(r['tasks']) for r in ledger]==list(range(2,17)), 'task range')
    cap = 8*(27816099840+40866693120)
    plans = {}
    for row in ledger:
        k = int(row['tasks'])
        selection = 2*(8+16+4*k*128)*2560*216
        diagnostics = k*40866693120//48
        cost = selection+diagnostics
        n = int(row['blocks'])
        check(n*cost<=cap<(n+1)*cost and n>=24, 'blocks')
        check([int(row[x]) for x in ('selection','diagnostics','unused')]==
              [selection*n,diagnostics*n,cap-cost*n], 'work')
        plans[k] = n

    def projection(m):
        original = (m['v']+m['c'])/2
        out = {}
        for k,n in plans.items():
            extra = k-2
            variance = 4*original+extra*m['v']
            for model in ('independent','shared'):
                if model=='shared':
                    variance += extra*(extra+3)*max(m['c'],0)
                out[model,k] = 1.96*math.sqrt(variance/n)/k
        return out

    def limits(row, draws, prefix=''):
        vals = sorted(x for x in draws if x is not None)
        for column,q in [('lower',.025),('upper',.975)]:
            equal(row[prefix+column],vals[math.ceil(len(vals)*q)-1] if vals else None)

    draws = defaultdict(list)
    rng = random.Random(30030)
    for _ in range(10000):
        m = components([sample[int(rng.random()*24)] for _ in range(24)])
        widths = projection(m)
        for key,val in {**m,**widths}.items():
            draws[key].append(val)
        for model in ('independent','shared'):
            draws[model].append(min(widths[model,k] for k in range(3,17)))

    m = components(sample)
    values = read('moments')
    check([row['metric'] for row in values]==list(m), 'moment names')
    for row in values:
        key = row['metric']
        equal(row['estimate'],m[key])
        limits(row,draws[key])
        equal(row['undefined'],draws[key].count(None))
        drops = [components(sample[:j]+sample[j+1:])[key] for j in range(24)]
        defined = [x for x in drops if x is not None]
        equal(row['drop_min'],min(defined,default=None))
        equal(row['drop_max'],max(defined,default=None))

    widths = projection(m)
    for row in ledger:
        k = int(row['tasks'])
        for model in ('independent','shared'):
            equal(row[model],widths[model,k])
            limits(row,draws[model,k],model+'_')
        if k>2:
            allowance = (.05*k/1.96)**2*plans[k]
            equal(row['max_new_variance'],(allowance-2*(m['c']+m['v']))/(k-2))
            equal(row['max_new_covariance'],(allowance-k*m['v']-2*m['c'])/((k-2)*(k+1)))
        else:
            check(row['max_new_variance']==row['max_new_covariance']=='','baseline limits')

    decision, = read('decision')
    equal(decision['cap'],cap)
    equal(decision['baseline'],widths['shared',2])
    equal(decision['limit'],.05)
    equal(decision['independent_floor'],1.96*math.sqrt(m['v']*1417620480/cap) if m['c']>=0 else None)
    action = 'pause'
    for model in ('independent','shared'):
        k = min(range(3,17), key=lambda j: widths[model,j])
        equal(decision[model+'_tasks'],k)
        equal(decision[model+'_minimum'],widths[model,k])
        limits(decision,draws[model],model+'_')
        if 0 < widths[model,k] <= .05:
            action = 'require_low_covariance' if model=='independent' else 'fresh_task_check'
    check(decision['action']==action, 'action')
    print('Verified 96 checkpoint tracks, 24 pairs, 15 panels, 10000 draws and decision',action)


if __name__ == '__main__':
    recount(Path(sys.argv[1]))

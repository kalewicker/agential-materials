"""Check the E2B-029 decision using just the public CSV files."""
import csv
import math
import random
import sys
from collections import Counter
from itertools import product
from pathlib import Path


def check(ok, message):
    if not ok:
        raise ValueError(message)


def recount(directory):
    def table(name):
        prefix = 'e2b-029-' if (directory/'e2b-029-decision.csv').exists() else ''
        with (directory/(prefix+name+'.csv')).open() as f:
            return [{k: int(v) if v.isdigit() else v for k, v in row.items()}
                    for row in csv.DictReader(f)]

    seeds = range(4101, 4125)
    stages = ('early', 'late')
    slots = iter(table('slots'))
    points = iter(table('checkpoints'))
    groups = {(r['stage'], r['arm'], r['task']): r for r in table('groups')}
    counts, headroom, delayed, yields = Counter(), Counter(), set(), Counter()
    acquired = {task: set() for task in 'VP'}
    frozen_hits = 0
    for s, a, h, t, f in product(seeds, 'BC', stages, 'VP', (0, 1)):
        row = next(slots)
        n = 40 if a=='B' else 36
        four = [next(points) for _ in range(4)]
        for r in [row, *four]:
            check(tuple(r[k] for k in ('seed','arm','stage','task','frozen')) == (s,a,h,t,f),
                  'record order')
        check([r['generation'] for r in four] == [1, n//2, 3*n//4, n], 'checkpoint')
        check(row['work']==70778880 and row['evaluations']==64*n and
              row['proposals']==(1-f)*62*(n-1), 'budget')
        passes, anchors = [], []
        for r in four:
            cells = [r['cell'+str(i)] for i in range(6)]
            passes.append(all(v/32 >= .8 for v in cells))
            anchors.append(min(r['maintain'],r['repair'])/32 >= .8)
            check((r['hits'], r['worst'], r['passed'], r['anchors']) ==
                  (sum(cells), min(cells), passes[-1], anchors[-1]), 'probe totals')
        clear = four[0]['hits']/192 <= .60
        changed = four[1]['code'] != four[0]['code']
        held = clear and all(anchors) and all(passes[1:])
        kept = held and changed
        check((row['founder'],row['winner']) == (four[0]['code'],four[-1]['code']), 'endpoints')
        if f:
            check(len({r['code'] for r in four})==1, 'frozen mutation')
            frozen_hits += held
            continue
        if clear and anchors[0]:
            headroom[h,t,s] += 1
        if h=='late' and four[0]['delayed'] >= 20:
            delayed.add((s,a))
        yields[s,h,a] += kept/2
        if kept:
            acquired[t].add(s)
        if passes[0]:
            fate = 'entry'
        elif passes[-1]:
            fate = 'winner'
        elif row['final_passing']:
            check(row['fate'] in ('tie','lower'), 'unselected')
            fate = row['fate']
        elif not row['first_discovery']:
            fate = 'absent'
        else:
            fate = 'descendants_failed' if row['passing_line_descendants'] else 'extinct'
        check(fate==row['fate'], 'partition')
        if fate != 'entry':
            counts[h,a,t,fate] += 1
        checks = dict(entry=passes[0], clear=clear, ambiguous=not (passes[0] or clear),
                      entry_anchors=anchors[0], final=passes[-1], final_anchors=anchors[-1],
                      retained=kept, clamp_loss=passes[-1] and four[-1]['clamp_worst']<26,
                      nonelite_retained=kept and max(row['elite1'],row['elite2'])<n//4)
        for field, expected in checks.items():
            check(row[field]==expected, field)
            counts[h,a,t,field] += expected
    check(next(points,None) is None and next(slots,None) is None, 'extra records')
    check(len(groups)==8, 'groups')
    for key, group in groups.items():
        for field in group.keys()-{'arm','stage','task','scheduled'}:
            check(counts[(*key,field)]==group[field] and group['scheduled']==24, 'group counts')
    blocks = table('blocks')
    check([b['seed'] for b in blocks]==list(seeds), 'block order')
    values = []
    for b in blocks:
        s = b['seed']
        early, late = (yields[s,h,'C']-yields[s,h,'B'] for h in stages)
        values.append((early,late,late-early,yields[s,'late','C']-yields[s,'early','C']))
        for h,a in product(stages,'BC'):
            check(float(b[h+a])==yields[s,h,a], 'arm yield')
        check(tuple(float(b[k]) for k in ('early','late','interaction','c_change'))==values[-1],
              'block contrasts')
    rng = random.Random(29029)
    draws = [[sum(col)/24 for col in zip(*(values[int(rng.random()*24)] for _ in seeds))]
             for _ in range(10000)]
    for j,r in enumerate(table('contrasts')):
        ordered = sorted(d[j] for d in draws)
        check((float(r['estimate']),float(r['lower']),float(r['upper']))==
              (sum(v[j] for v in values)/24,ordered[249],ordered[9749]), 'bootstrap')
    gate, = table('decision')
    conditions = [frozen_hits==0]
    check(gate['frozen_acquisitions']==frozen_hits, 'frozen')
    for h,t in product(stages,'VP'):
        total = sum(headroom[h,t,s]==2 for s in seeds)
        check(gate[h+'_'+t+'_headroom']==total, 'headroom')
        conditions.append(total>=12)
    for a in 'BC':
        total = sum((s,a) in delayed for s in seeds)
        check(gate['late_d_'+a]==total, 'delay')
        conditions.append(total>=12)
    for t in 'VP':
        check(gate['retained_blocks_'+t]==len(acquired[t]), 'task coverage')
        conditions.append(len(acquired[t])>=2)
    diffs = [v[1] for v in values]
    nonzero = 24-diffs.count(0)
    width = 1.96*math.sqrt(sum((d-sum(diffs)/24)**2 for d in diffs)/(23*192))
    conditions.extend((nonzero>=4, 0<width<=.05))
    check(gate['discordant_late']==nonzero and math.isclose(float(gate['projected_half_width']),width)
          and gate['feasible']==all(conditions), 'decision')
    print('Verified 384 forks, 1536 checkpoints, 24 blocks and feasibility', gate['feasible'])


if __name__ == '__main__':
    recount(Path(sys.argv[1]))

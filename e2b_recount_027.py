"""Recount E2B-027 founder choices and challenge winners without the search runner."""
import csv
import sys
from collections import Counter
from itertools import product
from math import comb
from pathlib import Path

from e2b_recount_025 import check, final_order, policy
from e2b_recount_026 import rates


def table(dst, name):
    with (dst/(name+'.csv')).open() as f:
        return list(csv.DictReader(f))


def population(f, seed, arm, flat, choice, branch, founder=None):
    generations = 36 if arm else 40
    order = final_order(seed, arm, branch, generations)
    for t in range(1, generations+1):
        pop = []
        for i in range(64):
            s,b,h,k,g,j,_,c,hits,rank,priority,tag = map(int,next(f).split())
            check((s,b,h,k,g,j,tag) == (seed,arm,flat,branch,t,i,choice), 'order')
            check(rank == (0 if flat and not branch else hits), 'selection')
            if t == 1 and branch:
                check(c == founder, 'founder clone')
            if t == generations:
                check(order[i] == priority, 'priority')
                pop.append((hits, -priority, c, i))
    return pop


def recount(dst):
    founders = iter(table(dst,'founders'))
    challenges = iter(table(dst,'slots'))
    passed = Counter()
    for start in range(3901,3949,12):
        batch = dst/str(start)
        scores = rates(batch/'counts.txt')
        with (batch/'births.txt').open() as f:
            for seed, arm, flat in product(range(start,start+12), range(2), range(2)):
                last = population(f, seed, arm, flat, 2, 0)
                for choice in range(2):
                    cell = 'SF'[flat]+'SF'[choice]
                    selected = max(last, key=lambda x: x[1]) if choice else max(last)
                    actual, negpriority, code, slot = selected
                    prior = next(founders)
                    check((int(prior['seed']),prior['arm'],prior['cell']) ==
                          (seed,'BC'[arm],cell), 'founder order')
                    check(tuple(int(prior[k]) for k in ('founder','slot','priority','r0_hits'))
                          == (code, slot, -negpriority, actual), 'founder choice')
                    for branch in range(10,14):
                        hits, _, winner, _ = max(population(f, seed, arm, flat, choice, branch, code))
                        row = next(challenges)
                        a, task, schedule = 'BC'[arm], 'XO'[branch>=12], ('fixed','crossed')[branch%2]
                        check((int(row['seed']),row['arm'],row['cell'],row['task'],row['schedule'])
                              == (seed,a,cell,task,schedule), 'challenge order')
                        entry, final = (scores[a,task,policy(c)] >= .8 for c in (code,winner))
                        check(tuple(int(row[k]) for k in ('founder','winner','hits','entry','final',
                              'gained','lost')) == (code,winner,hits,entry,final,
                              final and not entry,entry and not final), 'challenge outcome')
                        passed[seed,cell] += int(final)
            check(not f.read(), 'trailing births')
    check(next(founders,None) is None and next(challenges,None) is None, 'denominator')
    deltas = []
    for seed, row in enumerate(table(dst,'blocks'),3901):
        check(int(row['seed'])==seed and all(float(row[cell])*8 == passed[seed,cell]
              for cell in ('SS','SF','FS','FF')), 'block totals')
        deltas.append(passed[seed,'SS']-passed[seed,'FS'])
    check(len(deltas)==48, 'block count')
    n = sum(d != 0 for d in deltas)
    pos = sum(d > 0 for d in deltas)
    p = sum(comb(n,i) for i in range(pos,n+1))/2**n
    delta = sum(deltas)/384
    primary = next(r for r in table(dst,'effects') if r['contrast']=='SS-FS')
    check(abs(float(primary['delta'])-delta)<1e-9 and abs(float(primary['p'])-p)<1e-10
          and int(primary['supported']) == (delta>0 and p<=.05), 'decision')
    print('Verified 384 founder choices, 1536 final winners and 48 blocks', delta, p)


if __name__ == '__main__':
    recount(Path(sys.argv[1]))

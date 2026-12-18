"""Reconstruct archived initial and late winners and the E2B-028 acquisition test."""
import sys
from collections import Counter
from math import comb
from pathlib import Path
from e2b_recount_027 import check, final_order, policy, population, rates, table


def recount(dst):
    screen = table(dst, 'screen')
    check(len(screen)==192, 'screen count')
    reserved, seeds = {}, []
    for seed, b, c in zip(range(4001,4097), screen[::2], screen[1::2]):
        keep = min(int(b['hits']), int(c['hits'])) == 8
        for arm, row in enumerate((b,c)):
            check((int(row['seed']),row['arm'],int(row['enrolled'])) ==
                  (seed,'BC'[arm],keep), 'eligibility')
            reserved[seed,arm] = int(row['slot']), int(row['founder'])
        if keep:
            seeds.append(seed)
    prior = iter(table(dst,'founders'))
    slots = iter(table(dst,'slots'))
    differences = Counter()
    for start in range(0,len(seeds),12):
        batch = dst/str(start)
        scores = rates(batch/'counts.txt')
        with (batch/'births.txt').open() as f:
            for seed in seeds[start:start+12]:
                for arm in (0,1):
                    n = 36 if arm else 40
                    tree = [[list(map(int,next(f).split())) for _ in range(64)] for _ in range(n)]
                    for tag, t in enumerate((n-1,0)):
                        order = final_order(seed,arm,0,t+1)
                        slot = max(range(64), key=lambda j:(tree[t][j][8], -order[j]))
                        code = tree[t][slot][7]
                        check(tree[t][slot][8]==8, 'training ceiling')
                        if tag:
                            check((slot,code)==reserved[seed,arm], 'reserved winner')
                        origin = slot
                        for g in range(t,0,-1):
                            origin = tree[g][origin][6]
                        r = next(prior)
                        who = ('late','initial')[tag]
                        check((int(r['seed']),r['arm'],r['choice'])==(seed,'BC'[arm],who),
                              'founder order')
                        check(tuple(int(r[k]) for k in ('slot','founder','source_slot','source_hits'))
                              == (slot,code,origin,tree[0][origin][8]), 'ancestry')
                        for branch in range(10,14):
                            hits, _, winner, _ = max(population(f,seed,arm,0,tag,branch,code))
                            row = next(slots)
                            a, task, schedule = 'BC'[arm], 'XO'[branch>=12], ('fixed','crossed')[branch%2]
                            check((int(row['seed']),row['arm'],row['choice'],row['task'],row['schedule'])
                                  == (seed,a,who,task,schedule), 'slot order')
                            entry, final = (scores[a,task,policy(c)] >= .8 for c in (code,winner))
                            gained = final and not entry and code != winner
                            check(tuple(int(row[k]) for k in ('founder','winner','hits','entry','final',
                                  'gained','lost')) == (code,winner,hits,entry,final,gained,
                                  entry and not final), 'outcome')
                            differences[seed] += (1-2*tag)*int(gained)
            check(not f.read(), 'trailing records')
    check(next(prior,None) is None and next(slots,None) is None, 'extra rows')
    blocks = [r for r in table(dst,'groups') if r['group'].isdigit()]
    check([int(r['group']) for r in blocks]==seeds and
          all(8*float(r['delta'])==differences[int(r['group'])] for r in blocks), 'blocks')
    pos = sum(v>0 for v in differences.values())
    n = sum(v!=0 for v in differences.values())
    p = sum(comb(n,i) for i in range(pos,n+1))/2**n
    delta = sum(differences.values())/(8*len(seeds))
    result = table(dst,'decision')[0]
    check(abs(float(result['delta'])-delta)<1e-9 and abs(float(result['p'])-p)<1e-10 and
          int(result['supported']) == (delta>0 and p<=.05), 'decision')
    print('Verified', len(seeds), 'blocks, delta', delta, 'sign tail', p)


if __name__ == '__main__':
    recount(Path(sys.argv[1]))

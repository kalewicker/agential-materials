"""E2B-009 and E2B-010. Replay proposals and inherited populations before diagnostic scoring."""
import argparse
import json
import subprocess
from collections import Counter
from fractions import Fraction as Q
from math import comb
from pathlib import Path

from e2b_audit import require, tape, winner
from e2b_census import ROOT, PASS, csv_output, digest, effective, evaluate
from e2b_generalization import mean
from e2b_schedules import Random, fitness, mutate, pack, replay

SEEDS = range(2901,2925)
REPLICATION = range(3001,3025)
RULES = ('standard','restricted')


def challenge(records,seed,slow,branch,restricted,founder,*,shuffled=None):
    if shuffled:
        priorities = Random(tape(seed,slow+2,0,branch & ~1))
    rng = Random(tape(seed,slow,0,branch & ~1))
    arm,task = 'BC'[slow],'X' if branch<12 else 'O'
    generations = 36 if slow else 40
    previous = []
    first,changed,blocked,retained = {},set(),Counter(),set()
    neutral = draws = 0
    diversity = []
    for t in range(1,generations+1):
        current = []
        if previous:
            elite = sorted(range(64),key=lambda j:(-previous[j][2],order[j]))[:2]
        for i in range(64):
            fields = list(map(int,records.readline().split()))
            if shuffled is not None:
                require(len(fields)==11 and fields.pop()==shuffled,'tie policy order')
            require(len(fields)==10 and fields[:5]==[seed,slow,branch,t,i],'birth order')
            parent,proposal,hits,rule,inherited = fields[5:]
            require(rule==restricted,'rule order')
            p,expected = 0,founder
            if previous:
                p = elite[i] if i<2 else max((rng.below(64) for _ in range(3)),
                                              key=lambda j:(previous[j][2],-order[j]))
                expected = previous[p][1]
                if i>=2:
                    expected = mutate(expected,rng)
            require((p,expected)==(parent,proposal),'proposal replay')
            require(hits==fitness(effective(proposal),arm,task,seed,branch%2),'training hits')
            if previous and i>=2:
                draws += 1
                first.setdefault(proposal,t)
                if proposal!=previous[p][1]:
                    changed.add(proposal)
                    if hits==previous[p][2]:
                        neutral += 1
                        if restricted:
                            blocked[proposal] += 1
                            expected = previous[p][1]
            require(inherited==expected,'inheritance mismatch')
            current.append((p,inherited,hits))
        order = list(range(64))
        if shuffled:
            for j in range(63,0,-1):
                k = priorities.below(j+1)
                order[j],order[k] = order[k],order[j]
        previous = current
        if t>1:
            population = {c for _,c,_ in current}
            retained.update(population)
            diversity.append(len(population))
    require(draws==62*(generations-1) and sum(blocked.values())==neutral*restricted,'ledger')
    require(retained<=set(first)|{founder},'unknown inherited code')
    _,code,hits = min(enumerate(previous),key=lambda item:(-item[1][2],order[item[0]]))[1]
    row = dict(seed=seed,arm=arm,task=task,schedule='crossed' if branch%2 else 'fixed',
               rule=RULES[restricted],founder=founder,winner=code,hits=hits,
               evaluations=64*generations,work=64*generations*128*(24+13*(16+2*slow)),
               proposals=draws,distinct=len(first),diversity=mean(diversity),
               neutral=neutral,blocked=sum(blocked.values()))
    return row,first,changed,blocked,retained


def audit(records,seeds):
    searches = []
    for seed in seeds:
        rng = Random(seed)
        start = [pack(rng.below(256),[rng.below(15)-7 for _ in range(8)]) for _ in range(64)]
        for slow in (0,1):
            founder,_ = replay(records,seed,slow,0,start)
            for branch in range(10,14):
                for restricted in (0,1):
                    searches.append(challenge(records,seed,slow,branch,restricted,founder))
        print('Replayed block',seed,flush=True)
    require(not records.read(),'trailing births')
    totals = [sum(s[0][k] for s in searches) for k in ('evaluations','proposals','work')]
    require(totals==[len(seeds)*n for n in (38912,36704,8*(76021760+76087296))],'budget')
    return searches


def endpoints(search,good):
    row,first,changed,blocked,retained = search
    earliest = min((t for c,t in first.items() if c in good),default='')
    return dict(row,founder_pass=int(row['founder'] in good),discovery=int(bool(earliest)),
                first=earliest,changed_discovery=int(not changed.isdisjoint(good)),
                retained_pass=int(not retained.isdisjoint(good)),
                winner_pass=int(row['winner'] in good),
                robust_blocked=sum(n for c,n in blocked.items() if c in good))


def score_all(searches,binary,dst):
    keys = sorted({(r['arm'],r['task'],effective(c)) for r,first,*_ in searches
                   for c in [r['founder'],*first]})
    rates = evaluate(keys,binary,dst)
    rows = []
    for search in searches:
        r,first,*_ = search
        good = {c for c in [r['founder'],*first] if rates[r['arm'],r['task'],effective(c)]>=PASS}
        rows.append(endpoints(search,good))
    return rows


def summarize(name,rows):
    standard,restricted = rows[::2],rows[1::2]
    require(len(standard)==len(restricted)>0,'incomplete pairs')
    counts = Counter()
    for a,b in zip(standard,restricted):
        require((a['rule'],b['rule'])==RULES and all(a[k]==b[k] for k in
                ('seed','arm','task','schedule','founder','work','proposals')),'pair mismatch')
        counts[a['discovery'],b['discovery']] += 1
    difference = Q(counts[1,0]-counts[0,1],len(standard))
    summary = dict(group=name,pairs=len(standard),delta=difference,standard_only=counts[1,0],
                   restricted_only=counts[0,1],both=counts[1,1],neither=counts[0,0])
    for group in (standard,restricted):
        for k in ('founder_pass','discovery','changed_discovery','retained_pass','winner_pass',
                  'hits','distinct','diversity','neutral','blocked','robust_blocked'):
            fn = mean if k in ('hits','distinct','diversity') else sum
            summary[group[0]['rule']+'_'+k] = fn(r[k] for r in group)
    return summary


def decision(delta,positive,negative):
    if delta>0 and positive>negative:
        return 'replicate'
    if delta<0 and negative>positive:
        return 'investigate cost'
    return 'diagnose'


def replication_stats(deltas):
    require(len(deltas)==24,'replication block count')
    positive = sum(d>0 for d in deltas)
    negative = sum(d<0 for d in deltas)
    n = positive+negative
    tail = Q(sum(comb(n,k) for k in range(positive,n+1)),2**n)
    total = sum(deltas)
    leave_out = [Q(total-d,23) for d in deltas]
    labels = {'replicate':'directional replication','investigate cost':'reversal',
              'diagnose':'inconclusive'}
    return dict(decision=labels[decision(total,positive,negative)],sign_tail=str(tail),
                leave_one_min=str(min(leave_out)),leave_one_max=str(max(leave_out)))


def run(dst,search,census,replication=False):
    seeds = REPLICATION if replication else SEEDS
    mode = 'replication' if replication else 'pilot'
    require(len(seeds)==24 and set(SEEDS).isdisjoint(REPLICATION),'seed panels')
    dst.mkdir(parents=True)
    raw = dst/'births.txt'
    with raw.open('x') as f:
        subprocess.run([search,mode],stdout=f,check=True)
    with raw.open() as f:
        searches = audit(f,seeds)
    require(len(searches)==384 and sum(s[0]['work'] for s in searches)+48*4423680==29417275392,
            'total work')
    rows = score_all(searches,census,dst)
    groups = [summarize('all',rows)]
    for field in ('schedule','arm','task','seed'):
        for value in sorted({r[field] for r in rows}):
            groups.append(summarize(value,[r for r in rows if r[field]==value]))
    blocks = groups[-len(seeds):]
    require([b['group'] for b in blocks]==list(seeds) and all(b['pairs']==8 for b in blocks)
            and groups[0]['pairs']==192,'paired denominators')
    effect = groups[0]['delta']
    require(effect==mean(b['delta'] for b in blocks),'block weighting')
    positive = sum(b['delta']>0 for b in blocks)
    negative = sum(b['delta']<0 for b in blocks)
    result = decision(effect,positive,negative)
    csv_output(dst/'slots.csv',rows)
    csv_output(dst/'groups.csv',groups)
    manifest = dict(decision=result,positive=positive,negative=negative,
                    tied=len(blocks)-positive-negative,mode=mode,seeds=list(seeds),runner=digest(Path(__file__)),
                    search=digest(search),census=digest(census),
                    files={p.name:digest(p) for p in sorted(dst.iterdir())})
    if replication:
        manifest.update(replication_stats([b['delta'] for b in blocks]))
    (dst/'audit.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Audit passed',manifest['decision'],positive,negative)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination',type=Path)
    parser.add_argument('--replication',action='store_true',help='use the E2B-010 panel')
    args = parser.parse_args()
    run(args.destination,ROOT/'build/am_inheritance',ROOT/'build/am_census',args.replication)

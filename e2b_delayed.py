"""E2B-012. Paired short searches from neutral transitions with zero one-call access."""
import argparse
import json
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

from e2b_census import ROOT, PASS, KEYS, csv_output, digest, evaluate, require
from e2b_neutral import access, active, contrast, freeze, mean
from e2b_schedules import replay

SEEDS = range(3201,3225)
SIDES = ('parent','offspring')
FIELDS = ('by4','by8','discovery','winner_pass','diversity')


def context(row):
    return tuple(row[k] for k in KEYS)


def assign(screened):
    counts = Counter()
    pairs = []
    for r in sorted(screened,key=lambda r:(context(r),r['sample_hash'])):
        if r['parent_units'] or r['offspring_units']:
            continue
        require(not r['parent_pass'] and not r['offspring_pass'],'inconsistent eligibility')
        rank = counts[context(r)]
        counts[context(r)] += 1
        if rank<4:
            branch = (10 if r['task']=='X' else 12)+int(r['schedule']=='crossed')
            pairs.append(dict(r,branch=branch,rank=rank,stream=100+8*branch+rank))
    require(len({(r['seed'],r['arm'],r['stream']) for r in pairs})==len(pairs),'stream reuse')
    return pairs,counts


def screen(dst):
    raw = dst/'source.txt'
    with raw.open('x') as f:
        subprocess.run([ROOT/'build/am_schedules','delayed-sample'],stdout=f,check=True)
    sample,sha = freeze(raw,dst,seeds=SEEDS,experiment='E2B-012',count=8)
    contexts = defaultdict(set)
    for r in sample:
        contexts[r['arm'],r['task']].update((r['parent'],r['offspring']))
    scores = {}
    for key,codes in sorted(contexts.items()):
        scores.update(access(key,sorted(codes),dst,ROOT/'build/am_neighbors',ROOT/'build/am_census'))
    require(sha==digest(dst/'sample.csv'),'sample changed')
    screened = [contrast(r,scores) for r in sample]
    csv_output(dst/'screen.csv',screened)
    pairs,counts = assign(screened)
    ledger = []
    for seed in SEEDS:
        for arm in 'BC':
            for task in 'XO':
                for schedule in ('fixed','crossed'):
                    n = counts[seed,arm,task,schedule]
                    ledger.append(dict(seed=seed,arm=arm,task=task,schedule=schedule,
                                       qualifying=n,assigned=min(4,n),shortfall=max(0,4-n)))
    require(len(pairs)==sum(r['assigned'] for r in ledger),'assignment budget')
    csv_output(dst/'assignments.csv',ledger)
    if pairs:
        csv_output(dst/'starts.csv',pairs)
        frozen = digest(dst/'starts.csv')
        (dst/'starts.sha256').write_text(frozen+'\n')
        print('Frozen',len(pairs),'pairs',frozen,flush=True)
    return pairs


def requests(pairs,*,fresh=False):
    return ''.join(f"{r['seed']} {int(r['arm']=='C')} {r['branch']} {r['stream'] if fresh else r['rank']} "
                   f"{r['parent']} {r['offspring']}\n" for r in pairs)


def trace(f,r,side):
    first,diversity = {},[]
    def observe(t,pop):
        if t==1:
            require(all(h==r['hits'] for _,_,h in pop),'initial fitness')
            return
        diversity.append(len({c for _,c,_ in pop}))
        for _,c,_ in pop[2:]:
            first.setdefault(active(c),t-1)
    winner,hits = replay(f,r['seed'],int(r['arm']=='C'),r['branch'],[r[side]]*64,
                         stream=r['stream'],horizon=13,observe=observe)
    require(len(diversity)==12,'horizon')
    return first,winner,hits,mean(diversity)


def endpoints(result,good):
    first,winner,hits,diversity = result
    t = min((t for c,t in first.items() if c in good),default=0)
    require(t!=1,'round-one discovery')
    found = int(t>0)
    passed = int(active(winner) in good)
    require(passed<=found,'winner without discovery')
    return dict(first=t or '',by4=int(0<t<=4),by8=int(0<t<=8),discovery=found,
                winner=winner,hits=hits,winner_pass=passed,diversity=diversity)


def follow(dst,pairs,*,fresh=False):
    raw = dst/'follow.txt'
    with raw.open('x') as f:
        command = [ROOT/'build/am_delayed'] + (['fresh'] if fresh else [])
        subprocess.run(command,input=requests(pairs,fresh=fresh),text=True,stdout=f,check=True)
    require(digest(dst/'starts.csv')==(dst/'starts.sha256').read_text().strip(),'assignments changed')
    contexts = defaultdict(set)
    results = []
    with raw.open() as f:
        for i,r in enumerate(pairs):
            pair = {}
            codes = contexts[r['arm'],r['task']]
            for side in SIDES:
                result = trace(f,r,side)
                pair[side] = result
                codes.update(result[0])
                codes.update((active(result[1]),active(r[side])))
            results.append(pair)
            if (i+1)%64==0:
                print('Replayed',i+1,'pairs',flush=True)
        require(not f.read(),'extra follow-up births')
    passing = {}
    for key,codes in sorted(contexts.items()):
        directory = dst/('follow-'+''.join(key))
        directory.mkdir()
        rates = evaluate([(*key,c) for c in sorted(codes)],ROOT/'build/am_census',directory)
        passing[key] = {c for (_,_,c),v in rates.items() if v>=PASS}
        print('Verified',key,len(codes),'follow-up policies',flush=True)
    rows = []
    for r,pair in zip(pairs,results):
        good = passing[r['arm'],r['task']]
        row = {k:r[k] for k in (*KEYS,'sample_hash','stream','parent','offspring','hits')}
        for side in SIDES:
            require(active(r[side]) not in good,'robust start')
            row.update({side+'_'+k:v for k,v in endpoints(pair[side],good).items()})
        rows.append(row)
    return rows


def block(name,seed,rows):
    outcomes = Counter((r['parent_discovery'],r['offspring_discovery']) for r in rows)
    out = dict(group=name,seed=seed,n=len(rows),parent_only=outcomes[1,0],
               offspring_only=outcomes[0,1],both=outcomes[1,1],neither=outcomes[0,0])
    for field in FIELDS:
        for side in SIDES:
            k = side+'_'+field
            out[k] = mean(r[k] for r in rows) if rows else ''
        out['delta_'+field] = out['offspring_'+field]-out['parent_'+field] if rows else ''
    return out


def summary(name,rows,seeds=SEEDS):
    by_seed = defaultdict(list)
    for r in rows:
        by_seed[r['seed']].append(r)
    blocks = [block(name,s,by_seed[s]) for s in seeds]
    valid = [b for b in blocks if b['n']]
    differences = [b['delta_discovery'] for b in valid]
    pos = sum(d>0 for d in differences)
    neg = sum(d<0 for d in differences)
    omitted = [(sum(differences)-d)/(len(valid)-1) for d in differences] if len(valid)>1 else []
    out = dict(group=name,blocks=len(valid),positive=pos,negative=neg,tied=len(valid)-pos-neg,
               drop_min=min(omitted,default=''),drop_max=max(omitted,default=''))
    for k in ('n','parent_only','offspring_only','both','neither'):
        out[k] = sum(b[k] for b in blocks)
    for field in FIELDS:
        for prefix in (*SIDES,'delta'):
            k = prefix+'_'+field
            out[k] = mean(b[k] for b in valid) if valid else ''
    out['decision'] = ''
    if name=='all':
        effect = out['delta_discovery']
        out['decision'] = ('withheld' if len(valid)!=len(seeds) else
                           'benefit' if effect>0 and pos>neg else
                           'cost' if effect<0 and neg>pos else 'inconclusive')
    return out,blocks


def run(dst):
    dst.mkdir(parents=True)
    pairs = screen(dst)
    rows = follow(dst,pairs) if pairs else []
    if rows:
        csv_output(dst/'pairs.csv',rows)
    groups,blocks = [],[]
    subsets = {'all':rows}
    for field,values in [('arm','BC'),('task','XO'),('schedule',('fixed','crossed'))]:
        for v in values:
            subsets[v] = [r for r in rows if r[field]==v]
    for name,subset in subsets.items():
        totals,detail = summary(name,subset)
        groups.append(totals)
        blocks.extend(detail)
    csv_output(dst/'groups.csv',groups)
    csv_output(dst/'blocks.csv',blocks)
    work = sum(2*832*128*(24+13*(16+2*int(r['arm']=='C'))) for r in pairs)
    manifest = dict(decision=groups[0]['decision'],pairs=len(pairs),evaluations=1664*len(pairs),
                    proposals=1488*len(pairs),work=work,runner=digest(Path(__file__)),
                    binaries={n:digest(ROOT/'build'/('am_'+n)) for n in
                              ('schedules','neighbors','census','delayed')},
                    files={str(p.relative_to(dst)):digest(p) for p in sorted(dst.rglob('*')) if p.is_file()})
    (dst/'audit.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Audit passed',manifest['decision'])


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination',type=Path)
    run(parser.parse_args().destination)

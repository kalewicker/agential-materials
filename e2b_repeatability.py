"""E2B-013. Test selected E2B-012 differences on disjoint optimizer streams."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from fractions import Fraction as Q
from math import comb
from pathlib import Path

from e2b_delayed import ROOT, SIDES, context, access, csv_output, digest, follow, mean, require

PAIRS = ROOT/'reports/e2b-012-pairs.csv'
SCREEN = ROOT/'reports/e2b-012-screen.csv'
PAIR_SHA = 'c90f94d9775f4bb008e37128a9b37669a5ad74b888d19ed84f3790963a28f666'
SCREEN_SHA = '2e32cd0637783987da372ca999feab1908fb4107d64359e60afac49268dd4365'
N = 128


def direction(row):
    return int(row['offspring_discovery'])-int(row['parent_discovery'])


def match(rows):
    cases = sorted((r for r in rows if direction(r)),key=lambda r:(*context(r),r['sample_hash']))
    used = set()
    for case in cases:
        options = [r for r in rows if not direction(r) and context(r)==context(case)
                   and r['hits']==case['hits'] and r['sample_hash'] not in used]
        require(options,'no exact control')
        control = min(options,key=lambda r:(r['parent']!=case['parent'],r['sample_hash']))
        used.add(control['sample_hash'])
        yield case,control


def panel():
    require(digest(PAIRS)==PAIR_SHA and digest(SCREEN)==SCREEN_SHA,'input hashes')
    with PAIRS.open() as f:
        rows = list(csv.DictReader(f))
    with SCREEN.open() as f:
        screen = {r['sample_hash']:r for r in csv.DictReader(f)}
    require(len(rows)==722 and len(screen)==1536,'source count')
    items = []
    for j,pair in enumerate(match(rows)):
        for label,r in zip(('case','control'),pair):
            prior = screen[r['sample_hash']]
            require(context(r)==context(prior) and all(r[k]==prior[k] for k in (*SIDES,'hits'))
                    and prior['parent_units']==prior['offspring_units']=='0','screen alignment')
            seed,arm,task,schedule = context(r)
            items.append(dict(case=j+1,role=label,seed=int(seed),arm=arm,task=task,schedule=schedule,
                              sample_hash=r['sample_hash'],original_stream=int(r['stream']),
                              original_parent=int(r['parent_discovery']),
                              original_offspring=int(r['offspring_discovery']),
                              predicted=direction(r),branch=(10 if task=='X' else 12)+int(schedule=='crossed'),
                              parent=int(r['parent']),offspring=int(r['offspring']),hits=int(r['hits'])))
    require(len(items)==12 and len({r['sample_hash'] for r in items})==12,'panel size')
    return items


def starts(items):
    result = [dict(r,stream=1024+N*(r['case']-1)+i) for r in items for i in range(N)]
    streams = Counter(r['stream'] for r in result)
    require(streams==Counter({s:2 for s in range(1024,1792)}) and
            all(r['original_stream'] not in streams for r in items),'fresh streams')
    return result


def check_access(items,dst):
    contexts = defaultdict(set)
    for r in items:
        contexts[r['arm'],r['task']].update((r['parent'],r['offspring']))
    for key,codes in sorted(contexts.items()):
        scores = access(key,sorted(codes),dst,ROOT/'build/am_neighbors',ROOT/'build/am_census')
        require(all(v==(0,0) for v in scores.values()),'initial access')


def tail(support,against):
    n = support+against
    return Q(sum(comb(n,k) for k in range(support,n+1)),2**n)


def holm(tests):
    ordered = sorted(tests,key=tests.get)
    adjusted = {}
    running = Q(0)
    for i,k in enumerate(ordered):
        running = max(running,min(Q(1),(len(ordered)-i)*tests[k]))
        adjusted[k] = running
    return adjusted


def summarize(item,rows):
    require(len(rows)==N and len({r['stream'] for r in rows})==N,'stream count')
    counts = Counter((r['parent_discovery'],r['offspring_discovery']) for r in rows)
    a,b = counts[1,0],counts[0,1]
    out = dict(item,n=N,parent_only=a,offspring_only=b,both=counts[1,1],neither=counts[0,0],
               discordance=Q(a+b,N),delta=Q(b-a,N))
    for side in SIDES:
        for k in ('discovery','winner_pass','diversity'):
            field = side+'_'+k
            out[field] = mean(r[field] for r in rows)
    if item['role']=='case':
        support,against = (b,a) if item['predicted']==1 else (a,b)
        sign = 'matches' if support>against else 'reverses' if support<against else 'ties'
        out.update(support=support,against=against,direction=sign,p=tail(support,against))
    else:
        out.update(support='',against='',direction='',p='')
    return out


def analyze(items,rows):
    groups = defaultdict(list)
    for r in rows:
        groups[r['sample_hash']].append(r)
    summaries = [summarize(item,groups[item['sample_hash']]) for item in items]
    adjusted = holm({r['case']:r['p'] for r in summaries if r['role']=='case'})
    require(len(adjusted)==6,'test family')
    for r in summaries:
        case = r['role']=='case'
        r['adjusted'] = adjusted[r['case']] if case else ''
        r['repeatable'] = int(r['direction']=='matches' and r['adjusted']<=Q(1,20)) if case else ''
    return summaries


def write_results(path,summaries):
    # Preserve small nonzero tails that the shared fixed-decimal writer rounds to zero.
    output = []
    for row in summaries:
        values = dict(row)
        if row['role']=='case':
            for field in ('p','adjusted'):
                values[field] = format(float(row[field]),'.12g')
        output.append(values)
    csv_output(path,output)


def run(dst):
    dst.mkdir(parents=True)
    items = panel()
    assignments = starts(items)
    csv_output(dst/'panel.csv',items)
    csv_output(dst/'starts.csv',assignments)
    (dst/'starts.sha256').write_text(digest(dst/'starts.csv')+'\n')
    check_access(items,dst)
    rows = follow(dst,assignments,fresh=True)
    require(len(rows)==1536,'search count')
    for r,a in zip(rows,assignments):
        require(r['stream']==a['stream'] and r['sample_hash']==a['sample_hash'],'assignment order')
        r.update(case=a['case'],role=a['role'])
    summaries = analyze(items,rows)
    csv_output(dst/'streams.csv',rows)
    write_results(dst/'results.csv',summaries)
    passed = sum(r['repeatable'] for r in summaries if r['role']=='case')
    manifest = dict(pairs=PAIR_SHA,screen=SCREEN_SHA,repeatable=passed,
                    evaluations=len(rows)*1664,proposals=len(rows)*1488,
                    work=sum(1664*128*(24+13*(16+2*int(r['arm']=='C'))) for r in rows),
                    runner=digest(Path(__file__)),
                    binaries={n:digest(ROOT/'build'/('am_'+n)) for n in ('delayed','neighbors','census')},
                    files={str(p.relative_to(dst)):digest(p) for p in sorted(dst.rglob('*')) if p.is_file()})
    (dst/'audit.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Audit passed',passed,'of six repeatable')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination',type=Path)
    run(parser.parse_args().destination)

"""Audit E2B junction pilots without selecting or changing a genome."""
import argparse
import csv
import hashlib
from functools import lru_cache
from pathlib import Path
from itertools import product


def require(condition, message):
    if not condition:
        raise ValueError(message)


def decode(code):
    weights = [(code >> (4*(7-i)) & 15)-7 for i in range(8)]
    require(0 <= code < 1 << 40 and max(weights)<=7, 'bad genotype')
    return code >> 32, weights


def tape(seed, task, bank, i):
    mask = (1<<64)-1
    x = seed*2**32 + task*65536 + bank*256 + i
    for shift, multiplier in [(30,0xbf58476d1ce4e5b9),(27,0x94d049bb133111eb)]:
        x = ((x ^ (x>>shift))*multiplier) & mask
    return x ^ (x>>31)


@lru_cache(maxsize=50000)
def score(code, slow, seed, task, bank, edit=None, quadrant=None):
    mask, weights = decode(code)
    a,g,b,r,bias,m,n,p = [w if mask>>j & 1 else 0 for j,w in enumerate(weights)]
    successes = 0
    for i in range(32 if bank else 8):
        reverse = task==7 and bool(i & 4)
        if quadrant is not None and (2*reverse+i%2)!=quadrant:
            continue
        key = tape(seed,task,bank,8*(i//8)+2*((i//2)%2) if task==7 else i)
        duration = [1,2,6,7][i//8] if bank else 3+key%3
        sign = 1 if i&1 else -1
        gate = 1 if i&2 else -1
        kind = task or (6 if i&4 else 5)
        blocked = kind==2 and bool(i&4)
        trace = 0
        good = True
        for t in range(12):
            if kind==6 and t==8:
                gate = -sign
            cue = 0 if edit=="cue" or (kind in (3,4,7) and t>=duration) else sign
            trace = 0 if edit=="trace" else (3*trace+cue)/4
            signal = (reverse and t==7 and edit!="pulse") or (kind==4 and t==9)
            token = ((kind<=4 or kind==7) and t==8) or (kind==4 and t==10)
            drive = (a*cue + g*gate + b*sign*blocked + r*gate*signal
                     + bias + m*(trace if slow else cue) + n*(2*(key>>(32+t)&1)-1) + p*token)
            gate = 1 if drive>=0 else -1
            if token or (kind==5 and t in (5,8)) or (kind==6 and t==8):
                good &= gate == (-sign if blocked or t==10 or reverse else sign)
        successes += good
    return successes


def winner(pop,omit=-1):
    return max((i for i in range(64) if i!=omit), key=lambda i:pop[i][2])


def control_check(code, arm, seed, observed, hits, entry):
    def total(task=7, edit=None, quadrant=None):
        return sum(score(code,arm,seed,task,k,edit,quadrant) for k in (1,2))
    bins = [total(quadrant=i) for i in range(4)]
    edits = [total(edit=e) for e in ('cue','pulse','trace')]
    require(sum(bins)==hits and edits[:2]==[32,32], 'unbalanced intervention')
    require(arm or edits[2]==hits, 'trace clamp changed B')
    require(observed==bins+edits+([total(3)] if entry else []), 'control mismatch')
    return (3+int(entry))*64*(216+24*arm)


def audit(path, seeds, revised=False):
    controls = {}
    if revised:
        for line in (path/'controls.txt').read_text().splitlines():
            seed,arm,stream,t,*counts = map(int,line.split())
            key = seed,arm,stream,t
            require(key not in controls,'duplicate diagnostic')
            controls[key] = counts
        require(len(controls)==len(seeds)*32,'wrong control count')
    extra_work = 0
    raw = (path/'probes.txt').read_text().splitlines()
    probes = {}
    for line in raw:
        seed, arm, stream, t, *obs = map(int,line.split())
        probes[seed,arm,stream,t] = obs
    require(len(probes)==len(raw)==len(seeds)*64, 'bad probe count')
    rows = []
    births = 0
    selection_work = diagnostic_work = 0
    with (path/'births.txt').open() as records:
        for seed in seeds:
            for arm in (0,1):
                ng = (40,36)[arm]
                require(ng*64*(1728+192*arm)==4423680,'work')
                history = None
                for stream in [0,10,11,12,13,1,2,14,15,16,17]:
                    branch = stream>=10
                    task = 3+(stream-10)%4//2 if branch else stream
                    if revised and task==3:
                        task = 7
                    frozen = branch and stream%2
                    tree = []
                    for t in range(1,ng+1):
                        generation = []
                        for j in range(64):
                            s,c,h,u,k,parent,code,fit = map(int,next(records).split())
                            require((seed,arm,stream,t,j)==(s,c,h,u,k),'schedule')
                            require(0<=parent<64 and 0<=fit<=8,'range')
                            if t==1:
                                require(parent==0,'initial index')
                                if branch:
                                    require(code==founder,'founder mismatch')
                                elif history:
                                    require(code==history[j][1],'round discontinuity')
                            else:
                                prior = tree[-1][parent][1]
                                if j<2 or frozen:
                                    require(prior==code,'unexpected mutation')
                                if j<2:
                                    require(parent==winner(tree[-1],generation[0][0] if j else -1),'elite')
                                else:
                                    x,w = decode(prior)
                                    y,v = decode(code)
                                    require(bin(x^y).count('1')<=1 and sum(abs(i-l) for i,l in zip(w,v))<=1,
                                            'invalid mutation')
                            require(fit==score(code,arm,seed,task,0),'training score mismatch')
                            generation.append((parent,code,fit))
                            births += 1
                            selection_work += 192 + 8*12*(16+2*arm)
                        tree.append(generation)
                    if not branch:
                        if stream==0:
                            if not arm:
                                initial = tree[0]
                            else:
                                require([r[1] for r in initial]==[r[1] for r in tree[0]],'initial pairing')
                        history = tree[-1]
                        founder = history[winner(history)][1]
                        continue
                    idx = winner(tree[-1])
                    checkpoints = {0:(0,founder)}
                    for t in range(ng,0,-1):
                        parent,code,_ = tree[t-1][idx]
                        if t in (ng,3*ng//4,ng//2):
                            checkpoints[t] = (idx,code)
                        idx = parent
                    outcomes = []
                    diagnostics = {}
                    for t,(idx,code) in sorted(checkpoints.items()):
                        values = [score(code,arm,seed,f,k) for f,k in [(task,1),(task,2),(5,1),(6,1)]]
                        require(probes.pop((seed,arm,stream,t))==[idx,code,*values],'ancestry or held-out score')
                        diagnostic_work += 128*(24+12*(16+2*arm))
                        if task==7:
                            key = seed,arm,stream,t
                            require(key in controls, 'missing diagnostic')
                            counts = controls.pop(key)
                            if not t and not frozen:
                                diagnostics['D_entry'] = counts[-1]
                            if t==ng:
                                diagnostics.update(zip(('keep_left','keep_right','flip_left','flip_right',
                                                        'no_cue','no_pulse','no_trace'),counts))
                            extra_work += control_check(code,arm,seed,counts,
                                                        sum(values[:2]),not t and not frozen)
                        outcomes.append((sum(values[:2]),min(values[2:])>=26))
                    entry = outcomes[0][0]
                    behavioral = entry<=38 and all(q>=52 and ok for q,ok in outcomes[1:])
                    acquired = behavioral and checkpoints[ng//2][1]!=founder
                    rows.append(dict(seed=seed,arm='BC'[arm],stage='early' if stream<14 else 'late',
                                     task={3:'D',4:'O',7:'X'}[task],mode='frozen' if frozen else 'search',
                                     entry=entry,half=outcomes[1][0],three_quarters=outcomes[2][0],
                                     final=outcomes[3][0],anchors=''.join(str(int(a)) for q,a in outcomes),
                                     behavioral=int(behavioral),retained=int(acquired),**diagnostics))
        require(not records.readline() and not probes,'trailing rows')
    require(selection_work==len(seeds)*22*4423680,'selection ledger')
    require(diagnostic_work==len(seeds)*8*4*128*(216+240),'diagnostic ledger')
    require(not controls and extra_work==(len(seeds)*1459200 if revised else 0),
            'control ledger')
    return rows,births


def report(path, rows, births, revised=False):
    first = 'X' if revised else 'D'
    prefix = 'E2B-002 · Delayed context' if revised else 'E2B-001 · Engineered junction feasibility'
    diagnostic = 19961856 if revised else 11206656
    with (path/'branches.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    def select(**filters):
        return [r for r in rows if all(r[k]==v for k,v in filters.items())]
    lines = ['# '+prefix, '',
             f'Audited {births:,} candidate evaluations and {len(rows)} forks. Six paired blocks.',
             '', 'All counts below refer to search branches. Each arm and milestone has 12 scheduled objectives.',
             f'Search and frozen work totaled {6*22*4423680:,} units. Diagnostics used {diagnostic:,} additional units.',
             '', '| Stage | Arm | Entry pass | Ambiguous | Clear fail | Final pass | Anchors at end | Retained acquisitions |',
             '|---|---|---:|---:|---:|---:|---:|---:|']
    for stage,arm in product(('early','late'),'BC'):
        group = select(stage=stage,arm=arm,mode='search')
        counts = [sum(f(r) for r in group) for f in
                  (lambda r:r['entry']>=52,lambda r:39<=r['entry']<=51,lambda r:r['entry']<=38,
                   lambda r:r['final']>=52,lambda r:r['anchors'][-1]=='1',lambda r:r['retained'])]
        lines.append(f'| {stage} | {arm} | '+ ' | '.join(map(str,counts))+' |')
    lines.extend(['','| Seed | Early C−B | Late C−B | Change |','|---|---:|---:|---:|'])
    seeds = sorted({r['seed'] for r in rows})
    differences = []
    for seed in seeds:
        e,l = [sum((1 if r['arm']=='C' else -1)*r['retained'] for r in
                   select(seed=seed,stage=stage,mode='search'))/2 for stage in ('early','late')]
        differences.append([e,l,l-e])
        lines.append(f'| {seed} | {e:g} | {l:g} | {l-e:g} |')
    lines.append('| Mean | '+' | '.join(f'{sum(v)/len(v):.3f}' for v in zip(*differences))+' |')
    headroom = []
    for stage,task in product(('early','late'),first+'O'):
        count = sum(all(r['entry']<=38 for r in select(stage=stage,task=task,mode='search',seed=s))
                    for s in seeds)
        headroom.append(count)
    artifacts = sum(r['behavioral'] for r in select(mode='frozen'))
    go = min(headroom)>=3 and not artifacts and any(r['retained'] for r in rows)
    if revised:
        x_hits = sum(r['retained'] for r in select(task='X',mode='search'))
        go = go and x_hits>0
        lines.extend(['', f'Retained X acquisitions numbered {x_hits} across 24 search branches.'])
    lines.extend(['',f'Joint clear failures out of six in early {first}, early O, late {first} and late O were {headroom}.',
                  f'Frozen behavioral acquisitions were {artifacts} of 48.',
                  '', 'Feasibility gate **'+('pass' if go else 'stop')+'**.', ''])
    if revised:
        lines.extend(['## Search branches by challenge', '',
                      'Each row has six founders. D is a separate entry control on the same X founders.',
                      '', '| Stage | Arm | Task | D entry passes | Entry passes | Final passes | Retained |',
                      '|---|---|---|---:|---:|---:|---:|'])
        for stage,arm,task in product(('early','late'),'BC','XO'):
            group = select(stage=stage,arm=arm,mode='search',task=task)
            d = sum(r['D_entry']>=52 for r in group) if task=='X' else '—'
            entry = sum(r['entry']>=52 for r in group)
            final = sum(r['final']>=52 for r in group)
            hits = sum(r['retained'] for r in group)
            lines.append(f'| {stage} | {arm} | {task} | {d} | {entry} | {final} | {hits} |')
        lines.append('')
    for name in ['births.txt','probes.txt','branches.csv'] + (['controls.txt'] if revised else []):
        lines.append(f"- {name} SHA-256 `{hashlib.sha256((path/name).read_bytes()).hexdigest()}`")
    (path/'report.md').write_text('\n'.join(lines)+'\n')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    parser.add_argument('--002', dest='revised', action='store_true')
    args = parser.parse_args()
    seeds = range(2201,2207) if args.revised else range(2101,2107)
    report(args.directory,*audit(args.directory,seeds,args.revised),args.revised)

"""E2B-004. Audit coupled state counts using explicit sets of background tapes."""
import argparse
import csv
import json
import subprocess
from fractions import Fraction as Q
from pathlib import Path

from e2b_audit import decode, require
from e2b_generalization import KEYS, SOURCE, csv_output, digest, mean, noise_masks, original, panel

PRIOR = SOURCE.with_name('e2b-003-slots.csv')
LENGTHS, WAITS = range(1,8), range(8)
MASKS = {k:noise_masks(k) for k in range(3,18)}
FIELDS = ('first','switched','success','rescue','harm')
EDITS = ('intact','flip','clear')
COLUMNS = [edit+'_'+field for edit in EDITS for field in FIELDS]


def count(bits):
    return bits.bit_count() if hasattr(int,'bit_count') else bin(bits).count('1')


def reference(row, length, wait, slot, edit):
    mask, weights = decode(int(row['winner']))
    a,g,_,r,bias,m,n,p = [w if mask>>i&1 else 0 for i,w in enumerate(weights)]
    sign = 1 if slot&1 else -1
    x = row['task']=='X'
    final = -sign if not x or slot&4 else sign
    last = length+wait+(1 if x else 2)
    all_bits = (1<<(1<<(last+1)))-1
    right = all_bits if slot&2 else 0
    z = 0
    for t,positive in enumerate(MASKS[last+1]):
        if t==length:
            if edit=='flip':
                right ^= all_bits
            if edit=='clear':
                z = 0
        cue = sign if t<length else 0
        z = .75*z+.25*cue
        pulse = t==last-1 and final!=sign
        delivery = t==last or (not x and t==last-2)
        offset = a*cue+bias+m*(z if row['arm']=='C' else cue)+p*delivery
        after = 0
        for prev,group in ((1,right),(-1,all_bits^right)):
            drive = offset+(g+r*pulse)*prev
            if drive+n>=0:
                after |= group & positive
            if drive-n>=0:
                after |= group & (all_bits^positive)
        right = after
        aligned = right if final>0 else all_bits^right
        if t==last-1:
            switched = aligned
        if t==(last if x else last-2):
            first = aligned if x else all_bits^aligned
    return first,switched,first & aligned


def verify(row,raw):
    x = row['task']=='X'
    size = 8 if x else 4
    lines = raw.splitlines()
    require(len(lines)==56*size,'incomplete grid')
    grid,old = {},{}
    outcomes = 0
    for d in LENGTHS:
        for w in WAITS:
            sums = [0]*15
            total = 1<<(d+w+(2 if x else 3))
            for s in range(size):
                data = list(map(int,lines[((d-1)*8+w)*size+s].split()))
                require(data[:4]==[d,w,s,total] and len(data)==19,'grid key or width')
                masks = [reference(row,d,w,s,e) for e in EDITS]
                if row['arm']=='B':
                    require(masks[0]==masks[2],'B trace sham')
                base = masks[0][2]
                if d+w==(7 if x else 8):
                    old[d,s] = base
                expected = []
                for first,switched,success in masks:
                    expected.extend(map(count,(first,switched,success,success & ~base,base & ~success)))
                require(data[4:]==expected and all(0<=v<=total for v in expected),
                        f'count mismatch {d} {w} {s}')
                sums = [a+b for a,b in zip(sums,expected)]
                outcomes += 3*total
            grid[d,w] = dict(zip(COLUMNS,[Q(v,size*total) for v in sums]))
    return grid,old,outcomes


def replay(row,prior,old):
    banks = [list(original(int(row['seed']),row['task'],b)) for b in range(3)]
    scores = [sum((old[d,s]>>i)&1 for d,s,i in bank) for bank in banks]
    require(scores[0]==int(row['final_train']) and sum(scores[1:])==int(row['final_test']),
            'original totals')
    size,width = (8,9) if row['task']=='X' else (4,11)
    fresh = ((1<<(1<<width))-1) ^ sum(1<<i for i in {i for bank in banks for _,_,i in bank})
    require(count(fresh)==int(prior['new_prefixes']),'fresh tape count')
    for d in LENGTHS:
        rate = mean(Q(count(old[d,s]&fresh),count(fresh)) for s in range(size))
        require(abs(rate-Q(prior[f'new_d{d}']))<Q(1,10**9),'fresh diagonal')
    return [d for d,_,_ in banks[0]]


def summarize(row,grid,familiar):
    score = {k:v['intact_success'] for k,v in grid.items()}
    def change(i,j):
        return mean(abs(v-score[d+i,w+j]) for (d,w),v in score.items() if (d+i,w+j) in score)
    length,wait = change(1,0),change(0,1)
    clock = 7 if row['task']=='X' else 8
    pairs = [(f,u,clock-f,clock-u) for f in familiar for u in (1,2,6,7)]
    fa,ua,fb,ub = [mean(values) for values in zip(*(
        (score[f,a],score[u,a],score[f,b],score[u,b]) for f,u,a,b in pairs))]
    exposure,waiting = (fa-ua+fb-ub)/2,(fa-fb+ua-ub)/2
    require(exposure+waiting==fa-ub,'decomposition')
    metrics = dict(length=length,wait=wait,wait2=change(0,2),familiar=fa,unseen=ub,
                   loss=fa-ub,exposure=exposure,waiting=waiting)
    metrics.update({k:mean(v[k] for v in grid.values()) for k in COLUMNS})
    for edit in ('flip','clear'):
        gain = metrics[edit+'_success']-metrics['intact_success']
        require(gain==metrics[edit+'_rescue']-metrics[edit+'_harm'],'paired effect')
        metrics[edit+'_gain'] = gain
    flags = dict(robust=int(min(score.values())>=Q(4,5)),perfect=int(row['final_train']=='8'))
    for name,i,j in [('both',1,1),('length_only',1,0),('wait_only',0,1),('neither',0,0)]:
        flags[name] = int((bool(length),bool(wait))==(i,j))
    return metrics,flags


def predictions(row,grid):
    if row['seed']=='2201' and row['arm']=='B' and row['task']=='X':
        return sum(v['intact_success']==1-w%2 and v['flip_success']==w%2
                   for (d,w),v in grid.items())
    if tuple(row[k] for k in KEYS)==('2205','C','late','O'):
        return sum(v['intact_first']==v['intact_switched']==v['clear_success']==1
                   and v['intact_success']==int(7*(1-.75**d)*.75**(w+3)<1)
                   for (d,w),v in grid.items())
    return ''


def run(dst,binary):
    dst.mkdir(parents=True)
    rows = panel()
    require(digest(PRIOR)=='b40fe9bfbf05fe46846ad80a621ace4e1792fe7a564edad2451726fdf7aa51ad',
            'prior scores hash')
    with PRIOR.open() as f:
        prior = {tuple(r[k] for k in KEYS):r for r in csv.DictReader(f)}
    cells,slots,groups = [],[],[]
    totals = dict(X=0,O=0)
    for row in rows:
        key = tuple(row[k] for k in KEYS)
        identity = {k:row[k] for k in (*KEYS,'winner')}
        process = subprocess.run([binary],input=f"{int(row['arm']=='C')} {row['task']} {row['winner']}\n",
                                 text=True,stdout=subprocess.PIPE)
        (dst/('-'.join(key)+'.txt')).write_text(process.stdout)
        process.check_returncode()
        grid,old,n = verify(row,process.stdout)
        totals[row['task']] += n
        familiar = replay(row,prior[key],old)
        metrics,flags = summarize(row,grid,familiar)
        slots.append(dict(identity,**metrics,**flags,prediction_matches=predictions(row,grid)))
        cells.extend(dict(identity,length=d,wait=w,**v) for (d,w),v in grid.items())
    require(totals==dict(X=149230080,O=149230080) and len(cells)==2688,'budget')
    def group(name,subset):
        groups.append(dict(group=name,n=len(subset),
                           **{k:mean(s[k] for s in subset) for k in metrics},
                           **{k:sum(s[k] for s in subset) for k in flags}))
    group('all',slots)
    group('perfect',[s for s in slots if s['perfect']])
    for task in 'XO':
        for arm in 'BC':
            group(task+arm,[s for s in slots if s['task']==task and s['arm']==arm])
    for seed in range(2201,2207):
        group(str(seed),[s for s in slots if s['seed']==str(seed)])
    for name,records in [('cells',cells),('slots',slots),('groups',groups)]:
        csv_output(dst/(name+'.csv'),records)
    audit = dict(outcomes=totals,binary=digest(binary),runner=digest(Path(__file__)),
                 panel=digest(SOURCE),prior=digest(PRIOR),
                 files={p.name:digest(p) for p in sorted(dst.iterdir())})
    (dst/'audit.json').write_text(json.dumps(audit,indent=2)+'\n')
    print('Audit passed',totals)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination',type=Path)
    parser.add_argument('--binary',type=Path,default=Path('build/am_timing'))
    args = parser.parse_args()
    run(args.destination,args.binary)

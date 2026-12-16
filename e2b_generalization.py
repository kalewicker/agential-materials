"""E2B-003. Score the fixed panel, audit every outcome and emit paired summaries."""
import argparse
import csv
from fractions import Fraction as Q
import hashlib
import itertools
import json
from pathlib import Path
import subprocess

from e2b_audit import decode, require, tape

SOURCE = Path(__file__).resolve().parent/'reports/e2b-002-lineages.csv'
SHA = '9b1cce774428e1531974d5b330dbaf7f3b5f3fd9d7895e2416020339ef90c010'
CAP = 2069856, 471927168
KEYS = ('seed','arm','stage','task')
METRICS = ('train','old_test','FF','UF','FN','UN','FS','US','recombine',
           'duration_loss','tape_loss','interaction','silence_gain',
           'replace_duration','replace_tape','duration_flips','tape_flips',
           'duration_invariant','tape_invariant','un_pass')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def panel():
    require(digest(SOURCE)==SHA, 'winner panel hash')
    with SOURCE.open() as f:
        rows = list(csv.DictReader(f))
    expected = set(itertools.product(map(str,range(2201,2207)),'BC',('early','late'),'XO'))
    require(len(rows)==48 and {tuple(r[k] for k in KEYS) for r in rows}==expected,'panel slots')
    require(sum(r['final_train']=='8' for r in rows)==10,'training subset')
    return rows


def original(seed, task, bank):
    """Old scenarios as (duration, physical condition, causal tape prefix)."""
    x = task=='X'
    for i in range(32 if bank else 8):
        h = tape(seed,7 if x else 4,bank,i & ~5 if x else i)
        length = (1,2,6,7)[i//8] if bank else 3+h%3
        yield length, i%(8 if x else 4), (h>>32)%(512 if x else 2048)


def noise_masks(width):
    # Bit i is the outcome for tape i. At tick t the input alternates
    # between negative and positive runs of length 2**t.
    return [int(('1'*(1<<t)+'0'*(1<<t))*(1<<(width-t-1)),2) for t in range(width)]


MASKS = {w:noise_masks(w) for w in (9,11)}


def reference(code, slow, task, length, slot):
    """Evaluate all tapes simultaneously by propagating sets of right-facing gates."""
    mask, weights = decode(code)
    a,g,_,r,bias,m,n,p = [w if mask>>i&1 else 0 for i,w in enumerate(weights)]
    sign = 1 if slot&1 else -1
    x = task=='X'
    width = 9 if x else 11
    binary = (1 << (1<<width))-1
    silent = binary+1
    universe = binary|silent
    right = universe if slot&2 else 0
    success = universe
    z = 0
    for t,positive in enumerate(MASKS[width]):
        cue = sign if t<length else 0
        z = .75*z+.25*cue
        pulse = (t==7 and bool(slot&4)) if x else t==9
        deliver = t==8 or (not x and t==10)
        offset = a*cue + bias + m*(z if slow else cue) + p*deliver
        next_right = 0
        for prev,group in ((1,right),(-1,universe^right)):
            drive = offset+(g+r*pulse)*prev
            if drive+n>=0:
                next_right |= group & positive
            if drive-n>=0:
                next_right |= group & (binary^positive)
            if drive>=0:
                next_right |= group & silent
        right = next_right
        if deliver:
            target = -sign if slot&4 or t==10 else sign
            success &= right if target==1 else universe^right
    return success


def verify(row, raw):
    x = row['task']=='X'
    slow = row['arm']=='C'
    task,seed,code = row['task'],int(row['seed']),int(row['winner'])
    slots,size = (8,512) if x else (4,2048)
    lines = raw.splitlines()
    require(len(lines)==slots*7+2, 'row count')
    grid = {}
    for j,(length,slot) in enumerate(itertools.product(range(1,8),range(slots)),1):
        d,s,bits = lines[j].split()
        require((int(d),int(s))==(length,slot) and len(bits)==size+1
                and set(bits)<={'0','1'}, 'malformed grid')
        require(int(bits[::-1],2)==reference(code,slow,task,length,slot),
                f"independent mismatch {code} {length} {slot}")
        grid[length,slot] = bits
    banks = [list(original(seed,task,b)) for b in range(3)]
    counts = [sum(grid[d,s][i]=='1' for d,s,i in bank) for bank in banks]
    require(counts==list(map(int,lines[0].split())), 'replay mismatch')
    require(counts[0]==int(row['final_train']) and sum(counts[1:])==int(row['final_test']),
            'archive mismatch')
    episodes = 72+slots*7*(size+1)
    work = episodes*(240 if slow else 216)
    require([episodes,work]==list(map(int,lines[-1].split())), 'work mismatch')
    return grid,banks,(episodes,work)


def mean(values):
    values = list(values)
    return Q(sum(values),len(values))


def summarize(row,grid,banks):
    slots,size = (8,512) if row['task']=='X' else (4,2048)
    train = banks[0]
    familiar = [d for d,_,_ in train]
    unseen = [1,2,6,7]
    old = [i for _,_,i in train]
    excluded = {i for bank in banks for _,_,i in bank}
    fresh = sorted(set(range(size))-excluded)
    # Use integer success counts before taking means to retain exact equality.
    scores = {}
    for k,bits in grid.items():
        for name,tapes in [('F',old),('N',fresh),('S',[size])]:
            scores[k,name] = Q(sum(bits[t]=='1' for t in tapes),len(tapes))
    by_length = {(d,y):mean(scores[(d,s),y] for s in range(slots))
                 for d in range(1,8) for y in 'FNS'}
    result = {k:row[k] for k in (*KEYS,'winner')}
    result.update(train=Q(int(row['final_train']),8),old_test=Q(int(row['final_test']),64),
                  new_prefixes=len(fresh))
    for label,durations in [('F',familiar),('U',unseen)]:
        for y in 'FNS':
            result[label+y] = mean(by_length[d,y] for d in durations)
    ff,uf,fn,un = (result[k] for k in ('FF','UF','FN','UN'))
    result.update(recombine=result['train']-ff, duration_loss=(ff-uf+fn-un)/2,
                  tape_loss=(ff-fn+uf-un)/2, interaction=(fn-un)-(ff-uf),
                  silence_gain=result['US']-un, un_pass=int(un>=Q(4,5)))
    require(result['recombine']+result['duration_loss']+result['tape_loss']==result['train']-un,
            'loss decomposition')
    require(mean(scores[(d,s),'N'] for _,s,_ in train for d in unseen)==un,'joint replacement')
    result['replace_duration'] = mean(int(grid[d,s][i]) for _,s,i in train for d in unseen)
    result['replace_tape'] = mean(scores[(d,s),'N'] for d,s,_ in train)
    result['duration_flips'] = mean(int(grid[d,s][i]!=grid[d0,s][i])
                                    for d0,s,i in train for d in unseen)
    result['tape_flips'] = mean(abs(int(grid[d,s][i])-scores[(d,s),'N']) for d,s,i in train)
    result['duration_invariant'] = int(all(grid[d,s][:-1]==grid[1,s][:-1] for d,s in grid))
    result['tape_invariant'] = int(all(len(set(bits[:-1]))==1 for bits in grid.values()))
    result.update({f'new_d{d}':by_length[d,'N'] for d in range(1,8)})
    return result


def csv_output(path,records):
    with path.open('x',newline='') as f:
        out = csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n')
        out.writeheader()
        for row in records:
            out.writerow({k:f'{float(v):.10f}' if isinstance(v,Q) else v for k,v in row.items()})


def report(dst,results,totals):
    def groups():
        yield 'All',results
        for task in 'XO':
            for arm in 'BC':
                yield f'{task} {arm}',[r for r in results if r['task']==task and r['arm']==arm]
        yield 'Training 8/8',[r for r in results if r['train']==1]
    lines = ['# E2B-003 · Frozen generalization', '',
             f'Verified {totals[0]:,} simulated episodes and {totals[1]:,} provisional work units.',
             'All original training and test totals matched. All grid outcomes matched the independent evaluator.',
             'The 8/8 subset is descriptive. All other rows include winners regardless of performance.',
             '', '## Accuracy by duration and tape', '',
             'Percent correct, averaged equally over slots. F denotes familiar levels, U unseen durations, N new tapes and S silence. Duration comes first.',
             '', '| Panel | Slots | Train | Old test | FF | UF | FN | UN | FS | US | UN ≥ 80% |',
             '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    def values(group,keys):
        return ' | '.join(f'{float(100*mean(r[k] for r in group)):.2f}' for k in keys.split())
    for name,group in groups():
        vals = values(group,'train old_test FF UF FN UN FS US')
        lines.append(f"| {name} | {len(group)} | {vals} | {sum(r['un_pass'] for r in group)} |")
    lines.extend(['','## Losses and paired checks','',
                  'Losses and interactions are in percentage points. Positive losses indicate a decrease. '
                  'The last two columns show accuracy in percent when only one training factor changes.',
                  '', '| Panel | Recombination | Duration | Tape | Interaction | Silence gain | Replace duration | Replace tape |',
                  '|---|---:|---:|---:|---:|---:|---:|---:|'])
    for name,group in groups():
        vals = values(group,'recombine duration_loss tape_loss interaction silence_gain replace_duration replace_tape')
        lines.append(f'| {name} | {vals} |')
    lines.extend(['','## New tapes by cue length','',
                  '| Panel | 1 | 2 | 3 | 4 | 5 | 6 | 7 |','|---|---:|---:|---:|---:|---:|---:|---:|'])
    for name,group in groups():
        vals = values(group,' '.join(f'new_d{i}' for i in range(1,8)))
        lines.append(f'| {name} | {vals} |')
    lines.extend(['','## Training-perfect slots','',
                  'Each slot scored 8/8 in training. Percentages below use frozen controllers.',
                  '', '| Seed | Arm | Stage | Task | Old test | FF | UF | FN | UN | US |',
                  '|---:|---|---|---|---:|---:|---:|---:|---:|---:|'])
    for row in results:
        if row['train']==1:
            key = ' | '.join(row[k] for k in KEYS)
            lines.append(f"| {key} | {values([row],'old_test FF UF FN UN US')} |")
    (dst/'report.md').write_text('\n'.join(lines)+'\n')
    csv_output(dst/'slots.csv',results)
    blocks = []
    for seed in sorted(set(r['seed'] for r in results)):
        members = [r for r in results if r['seed']==seed]
        require(len(members)==8,'block size')
        blocks.append(dict(seed=seed,**{k:mean(r[k] for r in members) for k in METRICS}))
    csv_output(dst/'blocks.csv',blocks)


def evaluate(binary,row):
    command = f"{row['seed']} {int(row['arm']=='C')} {row['task']} {row['winner']}\n"
    return subprocess.check_output([binary],input=command,text=True)


def run(dst,binary):
    rows = panel()
    dst.mkdir(parents=True,exist_ok=False)
    manifest = dict(protocol='E2B-003',source=SHA,runner=digest(Path(__file__)),
                    binary=digest(binary),audit=digest(Path(__file__).with_name('e2b_audit.py')),
                    cap=CAP)
    (dst/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    totals = [0,0]
    results = []
    for index,row in enumerate(rows):
        episodes = (28728 if row['task']=='X' else 57372)+72
        units = episodes*(216 if row['arm']=='B' else 240)
        require(totals[0]+episodes<=CAP[0] and totals[1]+units<=CAP[1],'work cap')
        path = dst/f'slot-{index:02d}.txt'
        path.write_text(evaluate(binary,row))
        grid,banks,used = verify(row,path.read_text())
        totals = [a+b for a,b in zip(totals,used)]
        results.append(summarize(row,grid,banks))
    require(tuple(totals)==CAP,'ledger mismatch')
    report(dst,results,totals)
    outputs = {p.name:digest(p) for p in sorted(dst.iterdir())}
    (dst/'checksums.json').write_text(json.dumps(outputs,indent=2)+'\n')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--binary',type=Path,default=Path('build/am_transfer'))
    args = parser.parse_args()
    run(args.directory,args.binary.resolve(strict=True))

"""E2B-014. Pulse connection expression, matched-stream discovery and restoration."""
import argparse
import csv
import json
import subprocess
from fractions import Fraction as Q
from functools import lru_cache
from pathlib import Path
from statistics import median

from e2b_audit import decode, require, winner
from e2b_census import ROOT, PASS, csv_output, digest, evaluate
from e2b_neutral import access, active, mean
from e2b_repeatability import holm, tail
from e2b_schedules import bank, replay

PANEL = ROOT/'reports/e2b-013-panel.csv'
SHA = 'ef11bd679ca87914a74e85ae0857e6a0988f5442c576a90af94a492c6660b3d7'
STREAMS = range(2048,2304)
WEIGHTS = (-3,-2,-1)
BIT = 1<<35
READOUTS = ('ordinary','blocked','restored')


def expressed(code,blocked):
    return active(code & ~BIT if blocked else code)


@lru_cache(16384)
def behavior(code):
    """Gate decisions through delivery, one nine-bit word per training episode."""
    _,(a,g,_,r,bias,m,n,p) = decode(code)  # effective code
    words = []
    hits = 0
    for (length,wait,slot),prefixes in bank(3212,'X',False).items():
        require(length+wait==7,'event clock')
        sign = 1 if slot&1 else -1
        for prefix in prefixes:
            gate = 1 if slot&2 else -1
            z = word = 0
            for t in range(9):
                cue = sign if t<length else 0
                z = (3*z+cue)/4
                noise = 1 if prefix>>t&1 else -1
                drive = a*cue+(g+r*(t==7 and bool(slot&4)))*gate+bias+m*z+n*noise+p*(t==8)
                gate = 1 if drive>=0 else -1
                word = (word<<1)+int(gate>0)
            hits += gate==(-sign if slot&4 else sign)
            words.append(word)
    return hits,tuple(words)


def founders(dst):
    require(digest(PANEL)==SHA,'panel hash')
    with PANEL.open() as f:
        rows = [r for r in csv.DictReader(f) if r['case']=='2']
    codes = {decode(int(r[k]))[1][3]:int(r[k]) for r in rows for k in ('parent','offspring')}
    require(len(rows)==2 and set(codes)==set(WEIGHTS) and
            len({c & ~(15<<16) for c in codes.values()})==1,'founder contrast')
    require(all(not c&BIT for c in codes.values()) and
            len({active(c) for c in codes.values()})==1 and
            all(behavior(active(c))[0]==64 for c in codes.values()),'initial behavior')
    scores = access(('C','X'),sorted(codes.values()),dst,ROOT/'build/am_neighbors',ROOT/'build/am_census')
    require(all(v==(0,0) for v in scores.values()),'founder access')
    return codes


def read_tree(f,stream,blocked,code):
    tree = []
    replay(f,3212,1,10,[code]*64,stream=stream,horizon=13,
           observe=lambda t,pop:tree.append(pop),expression_mask=247 if blocked else 255)
    require(all(h==64 for _,_,h in tree[0]),'starting score')
    return tree


def locations(tree):
    for t,pop in enumerate(tree):
        for i,(parent,c,h) in enumerate(pop):
            yield t,i,parent,c,h


def activation(tree):
    mask = nonzero = None
    for t,i,_,c,_ in locations(tree):
        if c&BIT:
            if mask is None:
                mask = t,i
            if (c>>16)&15 != 7:
                nonzero = t,i
                break
    return mask,nonzero


def event(name,loc):
    t,i = loc if loc is not None else ('','')
    return {name+'_round':t,name+'_index':i}


def divergence(trees,blocked):
    first = dict(gate=None,hits=None,parent=None)
    for t,i,_,_,_ in locations(trees[0]):
        entries = [tree[t][i] for tree in trees]
        effective = {expressed(c,blocked) for _,c,_ in entries}
        parents = {p for p,_,_ in entries}
        hits = {h for _,_,h in entries}
        if blocked:
            require(len(effective)==len(parents)==1 and hits=={64},'clamp invariance')
        if len(effective)>1 and first['gate'] is None:
            decisions = [behavior(expressed(c,blocked)) for _,c,_ in entries]
            require([h for h,_ in decisions]==[h for _,_,h in entries],'gate trace score')
            if len({words for _,words in decisions})>1:
                first['gate'] = t,i
        if len(hits)>1 and first['hits'] is None:
            first['hits'] = t,i
        if len(parents)>1 and first['parent'] is None:
            first['parent'] = t,i
    if first['gate']:
        require(any(loc and loc<=first['gate'] for loc in (activation(tree)[1] for tree in trees)),
                'divergence before activation')
    if first['hits']:
        require(first['gate'] and first['gate']<=first['hits'],'score before behavior')
    if first['parent']:
        require(first['hits'] and first['hits'][0]<first['parent'][0],'selection before score')
    return {k:v for name,loc in first.items() for k,v in event(name,loc).items()}


def departure(ordinary,blocked):
    for t,i,p,c,h in locations(ordinary):
        other = blocked[t][i]
        require((p,c)==other[:2],'unmatched history before score change')
        if h!=other[2]:
            require(c&BIT,'clamp difference without mask')
            return t,i
    return None


def audit(f,codes,streams,*,check_end=True):
    keys,events,starts = set(),[],{}
    for stream in streams:
        trees = {(w,b):read_tree(f,stream,b,codes[w]) for w in WEIGHTS for b in (False,True)}
        for b in (False,True):
            events.append(dict(stream=stream,regime=READOUTS[int(b)],
                               **divergence([trees[w,b] for w in WEIGHTS],b)))
        for w in WEIGHTS:
            split = departure(trees[w,False],trees[w,True])
            for b in (False,True):
                tree = trees[w,b]
                mask,nonzero = activation(tree)
                starts[stream,w,b] = dict(**event('mask',mask),**event('nonzero',nonzero),
                                          **event('clamp_split',split))
                for _,_,_,c,_ in locations(tree):
                    keys.add(active(c))
                    if b:
                        keys.add(expressed(c,True))
        if (stream+1)%32==0:
            print('Replayed through',stream,flush=True)
    if check_end:
        require(not f.read(),'extra births')
    return keys,events,starts


def outcome(tree,good,blocked,*,allow_first=False):
    best = winner(tree[-1])
    _,code,hits = tree[-1][best]
    first = next(((t,i) for t,i,_,c,_ in locations(tree)
                  if t and i>=2 and expressed(c,blocked) in good),None)
    ancestry = None
    if first:
        t,i = first
        require(t>1 or allow_first,'unexpected first-round discovery')
        for j in range(t,0,-1):
            p,c,_ = tree[j][i]
            if c&BIT:
                ancestry = j,i
            i = p
        require(ancestry and not blocked,'discovery without pulse')
    passed = int(expressed(code,blocked) in good)
    require(not passed or first,'winner without proposal')
    return dict(**event('first',first),**event('ancestry_mask',ancestry),
                discovery=int(bool(first)),winner=code,training_hits=hits,winner_pass=passed)


def summarize(rows,streams):
    by_key = {(r['stream'],r['weight'],r['readout']):r for r in rows}
    require(len(rows)==len(by_key)==9*len(streams),'readout count')
    groups,contrasts = [],[]
    for mode in READOUTS:
        for w in WEIGHTS:
            subset = [by_key[s,w,mode] for s in streams]
            group = dict(readout=mode,weight=w,n=len(subset),hits=mean(r['training_hits'] for r in subset),
                         discovery=sum(r['discovery'] for r in subset),
                         winner_pass=sum(r['winner_pass'] for r in subset))
            for name in ('mask','nonzero','clamp_split','first','ancestry_mask'):
                rounds = [r[name+'_round'] for r in subset if r[name+'_round']!='']
                group[name+'_count'] = len(rounds)
                group[name+'_median'] = median(rounds) if rounds else ''
            groups.append(group)
    def compare(left,right):
        outcomes = [(by_key[(s,)+left]['discovery'],by_key[(s,)+right]['discovery']) for s in streams]
        a,b = outcomes.count((1,0)),outcomes.count((0,1))
        return dict(left_mode=left[1],left_weight=left[0],right_mode=right[1],right_weight=right[0],
                    left_only=a,right_only=b,both=outcomes.count((1,1)),neither=outcomes.count((0,0)),
                    delta=Q(a-b,len(streams)),p='',adjusted='',supported='')
    tests = {}
    for j,(a,b) in enumerate(((-3,-1),(-3,-2),(-2,-1))):
        c = compare((a,'ordinary'),(b,'ordinary'))
        tests[j] = tail(c['left_only'],c['right_only'])
        contrasts.append(c)
    for j,p in holm(tests).items():
        contrasts[j].update(p=format(float(tests[j]),'.12g'),adjusted=format(float(p),'.12g'),
                            supported=int(contrasts[j]['delta']>0 and p<=Q(1,20)))
    contrasts.append(compare((-3,'restored'),(-1,'restored')))
    contrasts.extend(compare((w,'ordinary'),(w,'restored')) for w in WEIGHTS)
    return groups,contrasts


def run(dst):
    dst.mkdir(parents=True)
    codes = founders(dst)
    raw = dst/'births.txt'
    binary = ROOT/'build/am_activation'
    requests = ''.join(f'{s} {b} {codes[w]}\n' for s in STREAMS for w in WEIGHTS for b in (0,1))
    (dst/'assignments.txt').write_text(requests)
    with raw.open('x') as f:
        subprocess.run([binary],input=requests,text=True,stdout=f,check=True)
    with raw.open() as f:
        keys,events,starts = audit(f,codes,STREAMS)
    require(len(starts)==1536 and len(events)==512,'stream ledger')
    rates = evaluate([('C','X',k) for k in sorted(keys)],ROOT/'build/am_census',dst)
    require(all(v==Q(1,2) for (_,_,k),v in rates.items() if (k>>16)&15==7),'pulse-free floor')
    good = {k for (_,_,k),v in rates.items() if v>=PASS}
    rows = []
    with raw.open() as f:
        for (s,w,b),measurements in starts.items():
            tree = [[tuple(map(int,next(f).split()[5:])) for _ in range(64)] for _ in range(13)]
            for mode in (('blocked','restored') if b else ('ordinary',)):
                rows.append(dict(stream=s,weight=w,readout=mode,**measurements,
                                 **outcome(tree,good,mode=='blocked')))
        require(not f.read(),'archive length')
    groups,contrasts = summarize(rows,STREAMS)
    for name,data in [('streams',rows),('divergence',events),('groups',groups),('contrasts',contrasts)]:
        csv_output(dst/(name+'.csv'),data)
    manifest = dict(panel=SHA,runner=digest(Path(__file__)),binary=digest(binary),
                    census=digest(ROOT/'build/am_census'),policies=len(keys),
                    ordered=all(r['supported'] for r in contrasts[:3]),
                    work=len(starts)*832*128*258,
                    files={str(p.relative_to(dst)):digest(p) for p in sorted(dst.rglob('*')) if p.is_file()})
    (dst/'audit.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Audit passed, ordered gradient:',manifest['ordered'])


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination',type=Path)
    run(parser.parse_args().destination)

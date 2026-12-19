"""E7-008. Matched one-step interventions on the two E7-007 histories."""
import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from e7_protection import (BITS, MAPS, RECORD, RULES, ZERO, books, csv_output, digest,
                           direction, dot, independent, passage, recount, require, write)

ROOT = Path(__file__).resolve().parent
REPORTS = ROOT/'reports'
LEDGER = '8cb06906f0d78c01200abdf437c7ca1259910895623d1e4a882240bfca91a50f'
ACTIONS = ('F','D','P')


def sign(x):
    return (x>0)-(x<0)


def radical(a,b,d):
    """Exact sign of a sqrt(d) + b, for d positive."""
    if not b or not a or (a>0)==(b>0):
        return sign(a+b)
    return sign(a)*sign(a*a*d-b*b)


def masks(values, error, f, p, d, code):
    # f and p are the full and protected Gram numerators (denominators
    # 16 and d). D scales the protected displacement by sqrt(d)/4.
    votes = [0,0,0]
    for i,v in enumerate(values):
        term = error*p[i]
        votes[0] |= int(16*v+error*f[i]>=0)<<i
        votes[1] |= int(radical(4*v,term,d)>=0)<<i
        votes[2] |= int(d*v+term>=0)<<i
    return [vote^code for vote in votes]  # bits set for errors


def partition(left,right):
    return BITS[right & ~left],BITS[left & ~right]


def measure(counts, active, prior, selected, wrong, incoming, margin, zero, weight):
    hit = 1<<selected
    others = active & ~hit
    current = prior & ~hit
    counts['writes'] += weight
    counts['selected_risk'] += weight*bool(active&hit)
    counts['others_risk'] += weight*BITS[others]
    counts['current_risk'] += weight*BITS[current]
    lost = []
    for action,miss in zip(ACTIONS,wrong):
        loss = miss&active
        lost.append(loss)
        counts[action+'_others'] += weight*BITS[miss&others]
        counts[action+'_total'] += weight*BITS[loss]
        counts[action+'_selected'] += weight*bool(loss&hit)
        counts[action+'_current'] += weight*BITS[miss&current]
        counts[action+'_errors'] += weight*bool(miss&incoming)
    counts['D_margin_sum'] += weight*margin
    counts['D_zero'] += weight*zero
    for label,i in [('direction',0),('rescale',1)]:
        for scope,eligible in [('others',others),('total',active)]:
            caused,avoided = partition(lost[i]&eligible,lost[i+1]&eligible)
            counts[label+'_'+scope+'_caused'] += weight*caused
            counts[label+'_'+scope+'_avoided'] += weight*avoided


def summarize(meta,c):
    row = dict(**meta,**c)
    row['D_mean_margin'] = row.pop('D_margin_sum')/c['writes']
    for action in ACTIONS:
        require(c[action+'_others']+c[action+'_selected']==c[action+'_total'],'partition')
    require(c['F_errors']==c['P_errors']==c['D_selected']==c['P_selected']==0,'controls')
    for scope in ('others','total'):
        for label,a,b in [('direction','F','D'),('rescale','D','P')]:
            field = label+'_'+scope
            row[field] = c[b+'_'+scope]-c[a+'_'+scope]
            require(row[field]==c[field+'_caused']-c[field+'_avoided'],'matched differences')
        require(row['direction_'+scope]+row['rescale_'+scope]==c['P_'+scope]-c['F_'+scope],
                'decomposition')
    return row


def replay(job):
    book,rev,source,cues,hashes = job
    order = 'reverse' if rev else 'listed'
    if rev:
        cues = cues[::-1]
    full,protected = (independent(cues,b) for b in (0,1))
    raw = bytearray()
    strata = defaultdict(Counter)
    totals = {k:Counter() for k in (4,8,12,16)}
    common = dict(book=book,order=order,source=RULES[source])
    choices = []
    for t,s in enumerate(cues):
        q,a,d,v = direction(cues[:t],s,True)
        require((q,d)==(protected[t][0],protected[t][1][t]), 'closest cue')
        require(dot(v,v)==4*d and dot(v,s)==d and (not t or dot(v,cues[q])==0),'norm')
        require([dot(x,v) for x in cues]==protected[t][1] and
                [4*dot(x,s) for x in cues]==full[t][1], 'coordinate shifts')
        choices.append((q+1 if t else 0,a/4))

    def visit(m,denom,ref,t,prefix,kept,correct):
        s = cues[t]
        q,a,d,vector = direction(cues[:t],s,source)
        _,f = full[t]
        _,p = protected[t]
        scale = p[t]
        before = dot(m,s)
        require(before==ref[t] and q==full[t][0], 'prior')
        for bit in (0,1):
            y = 2*bit-1
            k = t+1
            weight = MAPS>>k
            code = prefix+(bit<<t)
            error = y*denom-before
            state,newden = write(m,denom,y,before,d,vector)
            actual = [dot(state,x) for x in cues[:k]]
            next_ref = [d*b+error*g for b,g in zip(ref,p if source else f)]
            require(actual==next_ref[:k] and actual[t]==y*newden,'source predictions')
            right,alive = passage(kept,code,actual)
            if t:
                require(p[q]==0 and f[t]==16 and (not source or actual[q]==ref[q]*d),
                        'selected score')
                wrong = masks(ref[:k],error,f,p,scale,code)
                require(wrong[2*source]==((1<<k)-1)^right,'original action')
                if scale==16:
                    require(wrong[0]==wrong[1]==wrong[2], 'zero overlap')
                # D's response on x is prior + error*sqrt(1-r^2).
                polarity = radical(error,4*before,scale)
                require(bool(wrong[1]&(1<<t))==((polarity>=0)!=bit),'incoming direction')
                margin = y*(before+error*math.sqrt(scale)/4)/denom
                if polarity==0:
                    margin = 0.0
                measure(strata[abs(f[q])//4],kept,correct,q,wrong,1<<t,margin,polarity==0,weight)
            if k in totals:
                raw.extend(RECORD.pack(right,alive))
                prev = BITS[alive% (1<<(k-4))]
                for key,n in dict(maps=1,sustained=BITS[alive],final=BITS[right],first_four=BITS[alive&15],
                                  perfect=int(BITS[alive]==k),survivors=prev,
                                  additions=BITS[alive]-prev,reset=BITS[code]).items():
                    totals[k][key] += n*weight
            if k<16:
                visit(state,newden,next_ref,k,code,alive,right)

    visit(ZERO,1,[0]*16,0,0,0,0)
    import hashlib
    require(hashlib.sha256(raw).hexdigest()==hashes[f'{book}-{order}-{RULES[source]}.bin'],
            'mask hash')
    recount(raw,rev,totals)
    combined = Counter()
    rows = []
    for overlap,c in sorted(strata.items()):
        combined.update(c)
        rows.append(summarize(dict(**common,overlap=overlap/4),c))
    require(combined['writes']==15*MAPS and combined['selected_risk']+combined['others_risk']
            <=combined['writes']*15,'coverage')
    return summarize(common,combined),rows,totals,choices


def previous(name):
    with (REPORTS/f'e7-007-{name}.csv').open() as f:
        return list(csv.DictReader(f))


def verify(row,totals,choices):
    def matches(x):
        return int(x['book'])==row['book'] and x['order']==row['order']
    def arm(x):
        return matches(x) and x['rule']==row['source']
    require(choices==[(int(x['selected_tick']),float(x['overlap']))
                      for x in previous('selection') if matches(x)],'007 choice')
    old, = [x for x in previous('losses') if arm(x)]
    action = 'F' if row['source']=='full' else 'P'
    for name in ('selected','others'):
        require(int(old[name+'_at_risk'])==row[name+'_risk'] and
                int(old[name+'_lost'])==row[action+'_'+name],'007 losses')
    groups = [x for x in previous('groups') if arm(x)]
    require(len(groups)==4 and all(int(r[k])==v for r in groups
            for k,v in totals[int(r['load'])].items()),'007 checkpoints')


def reconcile(f,p):
    observed = p['P_total']-f['F_total']
    immediate = sum(r['P_total']-r['F_total'] for r in (f,p))/2
    history = sum(p[a+'_total']-f[a+'_total'] for a in ('F','P'))/2
    require(immediate+history==observed,'history accounting')
    return dict(book=f['book'],order=f['order'],observed=observed,immediate=immediate,history=history)


def dominant(rows,scope):
    for a,b in [('direction','rescale'),('rescale','direction')]:
        if all(r[a+'_'+scope]>max(0,r[b+'_'+scope]) for r in rows):
            return a
    return 'mixed'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    dst = parser.parse_args().destination
    dst.mkdir()
    manifest = REPORTS/'e7-007-manifest.json'
    require(digest(manifest)==LEDGER, '007 manifest')
    ledger = json.loads(manifest.read_text())
    require(ledger['work']==8*MAPS*7244 and not ledger['advance'],'007 work')
    panel = books()
    require(previous('cues')==[dict(book=str(b),id=str(i),**{f'x{j}':str(v) for j,v in enumerate(x)})
             for b,cues in enumerate(panel,1) for i,x in enumerate(cues)],'007 stimuli')
    jobs = [(b,r,h,cues,ledger['hashes']) for b,cues in enumerate(panel,1)
            for r in (0,1) for h in (0,1)]
    rows, strata = [], []
    with ProcessPoolExecutor(max_workers=4) as pool:
        for row,parts,totals,choices in pool.map(replay,jobs):
            verify(row,totals,choices)
            rows.append(row)
            strata.extend(parts)
    history = [reconcile(f,p) for f,p in zip(rows[::2],rows[1::2])]
    decision = dict(writes=sum(r['writes'] for r in rows),others=dominant(rows,'others'),
                    total=dominant(rows,'total'))
    for name,data in [('matched',rows),('overlap',strata),('history',history),('decision',[decision])]:
        csv_output(dst/(name+'.csv'),data)
    print(decision)


if __name__=='__main__':
    main()

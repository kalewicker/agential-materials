"""Check public E7-013 totals and optionally independently recount local choices."""
import argparse
import csv
import hashlib
import json
import math
import struct
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent/'reports'
ARMS = ('C','U','A','O','A_equal','O_equal')
BITS = [bin(x).count('1') for x in range(65536)]


def check(ok):
    if not ok:
        raise ValueError('inconsistent E7-013 evidence')


def read(name):
    with (ROOT/name).open() as src:
        return list(csv.DictReader(src))


def recount(data,b,order,rows):
    cues = [tuple(int(r[f'x{i}']) for i in range(8)) for r in read('e7-009-cues.csv')
            if r['book']==b]
    if order=='reverse':
        cues.reverse()
    bits = bytes.fromhex((ROOT/f'e7-010-patterns{b}.hex').read_text())
    prefix = [0]
    for i in range(65536):
        m = i if order=='reverse' else int(f'{i:016b}'[::-1],2)
        prefix.append(prefix[-1]+((bits[m//8]>>(m%8))&1))
    plans = []
    for t,s in enumerate(cues):
        dots = [sum(x*y for x,y in zip(s,q)) for q in cues[:t]]
        ds = [16]+[16-x*x for x in dots]
        c = min(range(1,t+1),key=ds.__getitem__) if t else 0
        equal = [j for j,z in enumerate(ds) if z==ds[c]]
        plans.append((ds,c,equal))
    counts = [[Counter() for _ in ARMS] for _ in range(2)]
    pos = 0
    head = struct.Struct('<BHHHd6B')
    for i in range(65536):
        code = int(f'{i:016b}'[::-1],2)
        for k in range(1,17):
            w = 65536>>k
            if i%w:
                continue
            depth,labels,risk,wrong,gap,*ids = head.unpack_from(data,pos)
            pos += head.size
            flips = struct.unpack_from(f'<{k}H',data,pos)
            pos += k*2
            check(depth==k and labels==code%(1<<k) and risk&wrong==0
                  and max(risk,wrong,*flips)<1<<(k-1) and gap>=0)
            ds,c,equal = plans[k-1]
            expected = [c,0]
            for pool in (range(k),equal):
                for mask in ((1<<k)-1,risk):
                    expected.append(min(pool,key=lambda j:(BITS[flips[j]&mask],j!=c,j)))
            check(ids==expected)
            base = flips[c]
            fit = prefix[i+w]-prefix[i]
            for j,choice in enumerate(ids):
                f = flips[choice]
                values = dict(first=BITS[risk&f],avoided=BITS[risk&base&~f],added=BITS[risk&f&~base],
                            errors=BITS[wrong^f],blocked=BITS[wrong&base&~f],extra=BITS[wrong&f&~base],
                            lost=BITS[f&~wrong],recovered=BITS[f&wrong],risk=BITS[risk],wrong=BITS[wrong],
                            matched_opportunity=int(gap>0 and ds[c]<16 and len(equal)>1),
                            squared=(2*gap)**2/ds[choice],writes=1)
                for group,mult in zip(counts,(w,fit)):
                    row = group[j]
                    for key,v in values.items():
                        row[key] += mult*v
    check(pos==len(data))
    for subset,group in zip(('all','fit'),counts):
        for arm,row in zip(ARMS,group):
            row['mean_squared'] = row.pop('squared')/row['writes']
            check(all(math.isclose(rows[subset,arm][key],v,rel_tol=1e-12) for key,v in row.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('local',type=Path,nargs='?')
    local = parser.parse_args().local
    evidence = read('e7-013-counts.csv')
    result = json.loads((ROOT/'e7-013-decision.json').read_text())
    old = json.loads((ROOT/'e7-012-decision.json').read_text())
    check(len(evidence)==72 and len(result['streams'])==4)
    oracle_ok = advance = True
    for b in ('1','2'):
        for order in ('listed','reverse'):
            def match(r):
                return str(r['book'])==b and r['order']==order
            table = {(r['subset'],r['arm']):{k:float(v) if k=='mean_squared' else int(v)
                     for k,v in r.items() if k not in ('book','order','subset','arm')}
                     for r in evidence if match(r)}
            for r in read('e7-012-counts.csv'):
                if match(r):
                    base = table[r['subset'],'C']
                    check(base['first']==int(r['segment']) and base['writes']==int(r['writes']))
                    for arm in ARMS:
                        row = table[r['subset'],arm]
                        check(row['first']==base['first']+row['added']-row['avoided']
                              and row['errors']==row['wrong']+row['lost']-row['recovered']
                              and row['recovered']==base['recovered']+row['extra']-row['blocked']
                              and row['mean_squared']<=base['mean_squared']+1e-12)
                        if arm.endswith('_equal'):
                            check(row['mean_squared']==base['mean_squared'])
            stream, = [r for r in result['streams'] if match(r)]
            for arm in ARMS:
                row = table['all',arm]
                check(stream[arm]==row['first'])
                if arm in ('A','C','U'):
                    check(stream['errors_'+arm]==row['errors'])
                check(all(v==table['fit',arm][k]+table['partial',arm][k]
                          for k,v in row.items() if k!='mean_squared'))
            c,u,a,o = [stream[x] for x in ARMS[:4]]
            check(c>0 and o<=min(c,u,a))
            oracle_ok &= 4*(c-o)>=c
            advance &= (4*(c-a)>=c and 2*(c-a)>=c-o and a<u
                        and all(stream['errors_A']<=stream['errors_'+x] for x in ('C','U')))
            key = f'{b}-{order}-D.bin'
            check(old['hashes'][key]==result['hashes'][key])
            if local:
                for filename in (key,f'{b}-{order}.bin'):
                    data = (local/filename).read_bytes()
                    check(hashlib.sha256(data).hexdigest()==result['hashes'][filename])
                recount(data,b,order,table)
    check(result['priority']==('reconsider directions' if not oracle_ok else
                               'longitudinal' if advance else 'selector diagnosis'))
    print('Verified E7-013',result['priority'])


if __name__=='__main__':
    main()

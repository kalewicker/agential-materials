"""Audit E7-012 public partitions and optionally recount local binary traces."""
import argparse
import csv
import hashlib
import json
import struct
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent/'reports'


def check(ok):
    if not ok:
        raise ValueError('E7-012 evidence mismatch')


def read(name):
    with (ROOT/name).open() as src:
        return list(csv.DictReader(src))


def recount(data,book,order,rows):
    # In depth-first leaf order, each prefix covers a contiguous leaf range.
    bits = bytes.fromhex((ROOT/f'e7-010-patterns{book}.hex').read_text())
    cumulative = [0]
    for i in range(65536):
        m = i if order=='reverse' else int(f'{i:016b}'[::-1],2)
        cumulative.append(cumulative[-1]+((bits[m//8]>>(m%8))&1))
    records = struct.iter_unpack('<B7HBB',data)
    counts = [Counter(),Counter()]
    for i in range(65536):
        for k in range(1,17):
            width = 65536>>k
            if i%width:
                continue
            depth,code,risk,d,m,r,g,s,n,miss = next(records)
            check(k==depth and code==int(f'{i:016b}'[::-1],2)%(1<<k)
                  and risk<1<<(k-1) and (d|m|r|g|s)&~risk==0
                  and s&g==s and g&m==g and g&r==g and 1<=n<=2*k+1 and miss<=1)
            values = dict(writes=1,D_margin_misses=miss,patterns=n,forced_writes=int(s!=0))
            for name,x in zip(('risk','D','M','R','grid','segment'),(risk,d,m,r,g,s)):
                values[name] = bin(x).count('1')
            for c,w in zip(counts,(width,cumulative[i+width]-cumulative[i])):
                for name,v in values.items():
                    c[name] += w*v
    check(next(records,None) is None)
    for key,c in zip(('all','fit'),counts):
        check(all(rows[key][name]==v for name,v in c.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('local',type=Path,nargs='?')
    local = parser.parse_args().local
    report = read('e7-012-counts.csv')
    decision = json.loads((ROOT/'e7-012-decision.json').read_text())
    hashes = json.loads((ROOT/'e7-009-manifest.json').read_text())['hashes']
    check(len(report)==12)
    votes = []
    for b in ('1','2'):
        for order in ('listed','reverse'):
            def match(r):
                return r['book']==b and r['order']==order
            rows = {r['subset']:{k:int(v) for k,v in r.items() if k not in ('book','order','subset')}
                    for r in report if match(r)}
            a = rows['all']
            check(all(v==rows['fit'][k]+rows['partial'][k] for k,v in a.items()))
            check(a['maps']==65536 and rows['fit']['maps']==(27874 if b=='1' else 24414))
            for r in rows.values():
                check(r['writes']==16*r['maps']==r['D_initial_errors']+r['D']+r['D_sustained16']
                      and r['M']-r['grid']==r['grid_saved']>=0
                      and r['grid']-r['segment']==r['extra_saved']>=0
                      and r['R']-r['segment']==r['R_saved']>=0)
            old, = [r for r in read('e7-009-groups.csv') if match(r) and r['rule']=='D' and r['load']=='16']
            check(int(old['sustained'])==a['D_sustained16'] and int(old['immediate'])-a['D']==a['D_sustained16'])
            key = f'{b}-{order}-D.bin'
            check(decision['hashes'][key]==hashes[key] and a['M']>0)
            votes.append(a['grid_saved']+a['extra_saved']>a['segment'])
            if local:
                for filename in (key,f'{b}-{order}.bin'):
                    data = (local/filename).read_bytes()
                    check(hashlib.sha256(data).hexdigest()==decision['hashes'][filename])
                recount(data,b,order,rows)
    check(decision['priority']==('magnitude' if all(votes) else 'mixed' if any(votes) else 'direction'))
    print('Verified E7-012',decision['priority'])


if __name__=='__main__':
    main()

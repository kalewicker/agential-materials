"""Verify E7-014 public gates and optionally reconstruct metrics from raw probe masks."""
import argparse
import csv
import hashlib
import json
import math
import struct
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent/'reports'
N = 65536
BITS = [bin(i).count('1') for i in range(N)]


def check(ok):
    if not ok:
        raise ValueError('E7-014 evidence mismatch')


def table(name):
    with (ROOT/f'e7-014-{name}.csv').open() as src:
        return list(csv.DictReader(src))


def recount(data,cp,groups,events,reverse):
    steps = struct.iter_unpack('<BBHHd',data)
    saved = struct.iter_unpack('<HH',cp)
    totals = {k:Counter() for k in (4,8,12,16)}
    trans = Counter()
    scores = {}
    # Traverse leaves in file order. Each shared prefix is read once.
    stack = [(0,0,0,0)]*17
    for i in range(N):
        code = int(f'{i:016b}'[::-1],2)
        for k in range(1,17):
            w = N>>k
            if i%w:
                continue
            old,alive,ever_recovered,hits = stack[k-1]
            before,j,now,kept,squared = next(steps)
            newest = 1<<(k-1)
            check(before<=1 and j<k and now<2*newest and squared>=0)
            correct = now&(newest-1)
            check(kept==((alive&correct)|(now&newest)))
            recovered = correct&~old
            ever_recovered |= recovered
            hits += int(bool(now&newest))
            stack[k] = now,kept,ever_recovered,hits
            for key,n in dict(before=int(before==bool(code&newest)),first_loss=BITS[alive&~now],
                    lost=BITS[old&~now],recovered=BITS[recovered],wrong_risk=k-1-BITS[old],
                    persistent=k-1-BITS[old|correct],moves=int(squared>0),mean_squared=squared/(16*N)).items():
                trans[key] += w*n
            if k in totals:
                check(next(saved)==(now,kept))
                for key,n in dict(immediate=hits,sustained=BITS[kept],final=BITS[now],
                        survivors=BITS[kept% (1<<(k-4))],never_recovered=k-BITS[now|ever_recovered],
                        first_four=BITS[kept&15],perfect=int(BITS[kept]==k)).items():
                    totals[k][key] += w*n
        scores[i if reverse else code] = (BITS[kept],BITS[now])
    check(next(steps,None) is None and next(saved,None) is None)
    for k,counts in totals.items():
        check(all(groups[k][key]==v for key,v in counts.items()))
    check(all(math.isclose(v,float(events[key]),rel_tol=1e-12) for key,v in trans.items()))
    return scores


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('local',type=Path,nargs='?')
    local = parser.parse_args().local
    ledger = json.loads((ROOT/'e7-014-manifest.json').read_text())
    old = json.loads((ROOT/'e7-009-manifest.json').read_text())
    check(ledger['histories']==16*N and ledger['writes']==256*N and len(ledger['hashes'])==32)
    votes = []
    for b in ('1','2'):
        for order in ('listed','reverse'):
            def stream(name):
                return [r for r in table(name) if r['book']==b and r['order']==order]
            scores,finals = {},{}
            for rule in 'DCUA':
                groups = {int(r['load']):{k:int(v) for k,v in r.items()
                          if k not in ('rule','order') and not k.startswith('mean_')}
                          for r in stream('groups') if r['rule']==rule}
                events, = [r for r in stream('events') if r['rule']==rule]
                last = finals[rule] = groups[16]
                check(int(events['before'])==8*N and last['immediate']-last['sustained']==int(events['first_loss'])
                      and last['final']==last['immediate']-int(events['lost'])+int(events['recovered']))
                check(all(r['maps']==N and r['reset']==k*N//2 for k,r in groups.items()))
                key = f'{b}-{order}-{rule}'
                if rule=='D':
                    check(old['hashes'][key+'.bin']==ledger['hashes'][key+'.bin'])
                else:
                    check(last['immediate']==16*N)
                if local:
                    raw = []
                    for ext in ('.trace','.bin'):
                        data = (local/(key+ext)).read_bytes()
                        check(hashlib.sha256(data).hexdigest()==ledger['hashes'][key+ext])
                        raw.append(data)
                    scores[rule] = recount(*raw,groups,events,order=='reverse')
                windows = []
                for k in (12,16):
                    row, = [r for r in stream('intervals') if r['rule']==rule and int(r['load'])==k]
                    prev = groups[k-4]['sustained']
                    gain = groups[k]['sustained']-prev
                    lost = prev-groups[k]['survivors']
                    ok = prev>0 and gain>=N and 10*lost<=prev
                    check((gain,lost,ok)==tuple(int(row[x]) for x in ('gain','lost','qualifies')))
                    windows.append(ok)
            # A is the final rule in the fixed loop.
            a = finals['A']
            passed = (all(windows) and 100*a['immediate']>=95*16*N and
                      a['sustained']-finals['D']['sustained']>=N and
                      a['sustained']>max(finals[r]['sustained'] for r in 'CU') and
                      a['final']==max(r['final'] for r in finals.values()))
            votes.append(passed)
            check([int(r['qualifies']) for r in stream('decision')]==[passed])
            for row in stream('pairs'):
                r = row['against']
                metric = row['metric']
                counts = tuple(int(row[k]) for k in ('better','tied','worse'))
                check(sum(counts)==N and int(row['gain'])==a[metric]-finals[r][metric])
                if local:
                    j = int(metric=='final')
                    diff = [scores['A'][i][j]-scores[r][i][j] for i in range(N)]
                    check(counts==(sum(x>0 for x in diff),diff.count(0),sum(x<0 for x in diff)))
    check(ledger['advance']==all(votes))
    print('Verified E7-014',votes)


if __name__=='__main__':
    main()

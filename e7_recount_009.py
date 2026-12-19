"""Read-only E7-009 closeout. No simulation imports or history generation."""
import csv
import hashlib
import json
import struct
import sys
from pathlib import Path

REPORTS = Path(__file__).resolve().parent/'reports'
N = 65536


def check(ok, field):
    if not ok:
        raise ValueError(field)


def masks(path, reverse, groups):
    records = struct.iter_unpack('<HH',path.read_bytes())
    totals = {t:[0]*6 for t in (4,8,12,16)}
    result = [None]*N
    pop = [bin(i).count('1') for i in range(N)]
    for i in range(N):
        for tick, counts in totals.items():
            weight = 2**(16-tick)
            if i%weight:
                continue
            right, kept = next(records)
            check(right<2**tick and right&kept==kept,'mask range')
            retained = pop[kept & (2**(tick-4)-1)]
            for j,v in enumerate((pop[right],pop[kept],retained,pop[kept]-retained,
                                  pop[kept&15],kept==2**tick-1)):
                counts[j] += weight*v
            if tick==16:
                result[i if reverse else int(format(i,'016b')[::-1],2)] = pop[kept]
    check(None not in result and next(records,None) is None,'map coverage')
    for tick,counts in totals.items():
        row = groups[tick]
        fields = ('final','sustained','survivors','additions','first_four','perfect')
        check([int(row[k]) for k in fields]==counts,'checkpoint recount')
        check(int(row['maps'])==N and int(row['reset'])==N*tick//2,'checkpoint coverage')
        check(float(row['accuracy'])==int(row['immediate'])/(tick*N),'immediate')
    return result


def recount(dst):
    hashes = {}
    for line in (REPORTS/'e7-009-original.sha256').read_text().splitlines():
        sha,name = line.split()
        check(hashlib.sha256((dst/name).read_bytes()).hexdigest()==sha,'changed '+name)
        if name.endswith('.bin'):
            hashes[name] = sha
    check(len(hashes)==12,'hash coverage')

    def rows(name):
        with (dst/(name+'.csv')).open() as f:
            return list(csv.DictReader(f))

    decisions = rows('decision')
    check({(r['book'],r['order']) for r in decisions}==
          {(b,o) for b in ('1','2') for o in ('listed','reverse')} and len(decisions)==4,'streams')
    advance = True
    for gate in decisions:
        b,o = gate['book'],gate['order']

        def subset(name,rule=None):
            return [r for r in rows(name) if r['book']==b and r['order']==o
                    and (rule is None or r['rule']==rule)]

        terms = {}
        for rule in 'FDP':
            groups = {int(r['load']):r for r in subset('groups',rule)}
            name = f'{b}-{o}-{rule}.bin'
            terms[rule] = masks(dst/name,o=='reverse',groups)
            immediate = int(groups[16]['immediate'])
            loss, = subset('losses',rule)
            check(immediate-sum(terms[rule])==int(loss['selected_lost'])+int(loss['others_lost']),
                  'loss partition')
            bands = subset('overlap',rule)
            check(sum(int(r['writes']) for r in bands)==N*16 and
                  sum(int(r['misses']) for r in bands)==N*16-immediate,'misses')
            windows = subset('intervals',rule)
            check([int(r['load']) for r in windows]==[12,16],'windows')
            for row in windows:
                tick = int(row['load'])
                old = int(groups[tick-4]['sustained'])
                kept = int(groups[tick]['survivors'])
                gain = int(groups[tick]['sustained'])-old
                check((old,old-kept,gain)==tuple(int(row[k]) for k in ('old','lost','gain')),
                      'interval counts')
                check(int(row['qualifies'])==(old>0 and kept/old>=.90 and gain>=N),'window gate')
            if rule=='D':
                check(float(gate['accuracy'])==immediate/(N*16),'accuracy')
                passed = immediate/(N*16)>=.95 and all(int(r['qualifies']) for r in windows)
        for row in subset('pairs'):
            diff = [d-x for d,x in zip(terms['D'],terms[row['against']])]
            check((sum(x>0 for x in diff),diff.count(0),sum(x<0 for x in diff),sum(diff))==
                  tuple(int(row[k]) for k in ('better','tied','worse','gain')),'pair counts')
        gain = (sum(terms['D'])-sum(terms['F']))/N
        check(float(gate['gain_vs_F'])==gain and int(gate['qualifies'])==(passed and gain>=1),
              'decision')
        advance &= passed and gain>=1

    # 16 scans with a total of 120 earlier cues, 136 intact and 40 reset probes.
    work = 16*(8+8+71+9)+120*25+(136+40)*16+4*9
    check(work==7388,'unit work')
    ledger = dict(histories=len(hashes)*N,units_per_history=work,work=len(hashes)*N*work,
                  advance=advance,hashes=hashes)
    manifest = REPORTS/'e7-009-manifest.json'
    if manifest.exists():
        check(ledger==json.loads(manifest.read_text()),'published manifest')
    print(json.dumps(ledger,indent=2))


if __name__=='__main__':
    recount(Path(sys.argv[1]))

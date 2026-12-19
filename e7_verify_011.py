"""Cross-check published E7-011 counts and reconstruct the decision."""
import csv
import json
from pathlib import Path

root = Path(__file__).resolve().parent/'reports'


def rows(name):
    with (root/f'e7-011-{name}.csv').open() as src:
        return list(csv.DictReader(src))


def check(ok):
    if not ok:
        raise ValueError('inconsistent E7-011 evidence')


ledger = json.loads((root/'e7-011-manifest.json').read_text())
baseline = json.loads((root/'e7-009-manifest.json').read_text())
check(ledger['histories']==786432 and ledger['units_per_history']==23772
      and ledger['work']==23772*786432)
groups = rows('groups')
pairs = rows('pairs')
decisions = rows('decision')
check((len(groups),len(pairs),len(decisions))==(48,48,4))
passed = []
for b in ('1','2'):
    for order in ('listed','reverse'):
        def stream(row):
            return row['book']==b and row['order']==order

        key = f'{b}-{order}-D.bin'
        check(ledger['hashes'][key]==baseline['hashes'][key])
        table = {(r['rule'],int(r['load'])):r for r in groups if stream(r)}
        def count(rule,metric,k=16):
            return int(table[rule,k][metric])

        margin = count('R','immediate')*100>=95*1048576
        intervals = True
        for k in (12,16):
            previous = count('R','sustained',k-4)
            survivors = count('R','survivors',k)
            intervals &= (previous>0 and 10*(previous-survivors)<=previous
                          and count('R','sustained',k)-previous>=65536)
        for rule in ('D','M'):
            for metric in ('sustained','final'):
                part = {p['subset']:p for p in pairs if stream(p) and
                        p['against']==rule and p['metric']==metric}
                for field in ('better','tied','worse','maps','R','control'):
                    check(int(part['all'][field])==sum(int(part[x][field]) for x in ('fit','partial')))
                for p in part.values():
                    check(sum(int(p[x]) for x in ('better','tied','worse'))==int(p['maps']))
                check(int(part['all']['maps'])==65536 and int(part['all']['R'])==count('R',metric)
                      and int(part['all']['control'])==count(rule,metric))
                threshold = (65536 if rule=='D' else 1) if metric=='sustained' else 0
                margin &= count('R',metric)-count(rule,metric)>=threshold
        passed.append(intervals and margin)
        check([int(d['qualifies']) for d in decisions if stream(d)]==[int(passed[-1])])
check(all(passed)==ledger['advance'])
print('Verified E7-011 summary partitions and decisions',passed)

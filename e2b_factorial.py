"""E2B-023. Cross elite and tournament tie orders on matched fresh streams."""
import argparse
import json
import shutil
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from e2b_exploration import parent_use, verified
from e2b_repeatability import tail
from e2b_ties import (MODES, PASS, Q, ROOT, csv_output, digest, evaluate, key, panel,
                      priorities, replay, require)

RULES = ('II', 'RI', 'IR', 'RR')
METRICS = ('behaviors', 'depth', 'discovery', 'final')
N = 32


def streams(seed):
    start = 32768 + N*(seed-3501)
    return range(start, start+N)


def read(f, stream, blocked, code, orders, rule):
    tree = []
    replay(f, 3212, 1, 10, [code]*64, stream=stream, horizon=13,
           observe=lambda t, pop: tree.append(pop), expression_mask=247 if blocked else 255,
           pin_pulse=-1, priorities=orders if rule[0] == 'R' else None,
           tournament_orders=orders if rule[1] == 'R' else [range(64)]*12)
    require(all(h == 64 for _, _, h in tree[0]), 'initial score')
    if blocked:
        require(all(h == 64 for pop in tree for _, _, h in pop), 'blocked score')
    return tree


def matched(tree, rule, blocked, seen):
    first = [c for _, c, _ in tree[1]]
    require(seen.setdefault('first', first) == first, 'first round drift')
    if blocked:
        for axis, slots in enumerate((slice(0, 2), slice(2, 64))):
            choices = [p for pop in tree[1:] for p, _, _ in pop[slots]]
            require(seen.setdefault((axis, rule[axis]), choices) == choices, 'parent drift')


def measure(tree, labels, good):
    depth = [0]*64
    repertoire = set()
    passes = 0
    for pop in tree[1:]:
        depth, _ = parent_use([p for p, _, _ in pop], depth)
        for _, c, _ in pop[2:]:
            policy = key(c)
            repertoire.add(labels[policy])
            passes += policy in good
    final = sum(key(c) in good for _, c, _ in tree[-1])
    require(not final or passes, 'pass without discovery')
    return dict(behaviors=len(repertoire), depth=Q(sum(depth[2:]), 62),
                discovery=int(bool(passes)), final=int(bool(final)),
                passing_births=passes, final_count=final)


def contrasts(cells):
    ii, ri, ir, rr = (cells[r] for r in RULES)
    elite = Q(ri-ii+rr-ir, 2)
    tournament = Q(ir-ii+rr-ri, 2)
    require(elite+tournament == rr-ii and elite-tournament == ri-ir, 'factorial accounting')
    return dict(elite=elite, tournament=tournament, combined=rr-ii,
                interaction=rr-ri-ir+ii, single_difference=ri-ir,
                elite_at_I=ri-ii, elite_at_R=rr-ir, tournament_at_I=ir-ii, tournament_at_R=rr-ri)


def sign_test(values):
    pos = sum(v > 0 for v in values)
    neg = sum(v < 0 for v in values)
    p = min(Q(1), 2*tail(max(pos, neg), min(pos, neg)))
    return p, int(p <= Q(1, 20) and sum(values)*(pos-neg) > 0)


def summarize(rows, founders):
    index = {(r['stream'], r['mode'], r['rule']): r for r in rows}
    require(len(rows) == len(index) == 8192, 'panel size')
    groups, details, effects = [], [], []
    for mode in MODES:
        for metric in METRICS:
            data = []
            for seed in founders:
                cells = {rule: Q(sum(index[s, mode, rule][metric] for s in streams(seed)), N)
                         for rule in RULES}
                effects_by_seed = contrasts(cells)
                data.append(effects_by_seed)
                details.append(dict(mode=mode, metric=metric, seed=seed, **cells, **effects_by_seed))
            means = {r: sum(row[r] for row in details[-32:])/32 for r in RULES}
            groups.append(dict(mode=mode, metric=metric, streams=1024, **means))
            for field, mean in contrasts(means).items():
                values = [d[field] for d in data]
                require(len(values) == 32 and sum(values) == 32*mean, 'paired mean')
                drops = [(sum(values)-v)/31 for v in values]
                p = supported = ''
                if (mode, metric, field) == ('restored', 'behaviors', 'single_difference'):
                    p, supported = sign_test(values)
                    p = format(float(p), '.12g')
                effects.append(dict(mode=mode, metric=metric, contrast=field, delta=mean,
                                    positive=sum(v > 0 for v in values),
                                    negative=sum(v < 0 for v in values), tied=values.count(0),
                                    drop_min=min(drops), drop_max=max(drops), p=p, supported=supported))
    return groups, details, effects


def requests(batch):
    return ''.join(f'{s} {b} {code} {int(rule[0]=="R")} {int(rule[1]=="R")}\n'
                   for _, s, code in batch for b in (0, 1) for rule in RULES)


def search_batch(part):
    path, batch = part
    with path.open('x') as out:
        subprocess.run([ROOT/'build/am_activation', 'factorial'], input=requests(batch),
                       text=True, stdout=out, check=True)
    with path.open('rb') as f:
        return {key(int(line.split()[6])) for line in f}


def signatures(policies):
    return [(c, verified(c)) for c in policies]


def audit_batch(part, labels, good):
    path, batch = part
    rows = []
    with path.open() as f:
        for seed, s, code in batch:
            seen = {}
            orders = priorities(s)
            for b, mode in enumerate(MODES):
                for rule in RULES:
                    tree = read(f, s, b, code, orders, rule)
                    matched(tree, rule, b, seen)
                    rows.append(dict(seed=seed, stream=s, mode=mode, rule=rule,
                                     **measure(tree, labels, good)))
        require(not f.read(), 'extra births')
    return rows


def run(dst):
    founders = panel()
    jobs = [(seed, s, codes[-1]) for seed, codes in founders.items() for s in streams(seed)]
    require(len(jobs) == len({s for _, s, _ in jobs}) == 1024, 'assignment count')
    dst.mkdir(parents=True)
    (dst/'assignments.txt').write_text(requests(jobs))
    parts = [(dst/f'batch-{i}.txt', jobs[i*256:(i+1)*256]) for i in range(4)]
    census = ROOT/'build/am_census'
    with ProcessPoolExecutor(max_workers=4) as pool:
        policies = sorted(set().union(*pool.map(search_batch, parts)))
        print('Search complete', len(policies), 'policies', flush=True)
        pending = [pool.submit(signatures, policies[i::4]) for i in range(4)]
        rates = evaluate([('C', 'X', c) for c in policies], census, dst)
        good = {c for (_, _, c), rate in rates.items() if rate >= PASS}
        classes, labels = {}, {}
        for result in pending:
            for c, signature in result.result():
                labels[c] = classes.setdefault(signature, len(classes))
        require(len(labels) == len(policies), 'signature coverage')
        print('Verified', len(classes), 'trajectories', flush=True)
        audits = [pool.submit(audit_batch, part, labels, good) for part in parts]
        rows = [r for task in audits for r in task.result()]
    groups, details, effects = summarize(rows, founders)
    with (dst/'births.txt').open('xb') as out:
        for path, _ in parts:
            with path.open('rb') as f:
                shutil.copyfileobj(f, out)
    for name, records in [('groups', groups), ('founders', details), ('effects', effects),
                          ('streams', rows)]:
        csv_output(dst/(name+'.csv'), records)
    manifest = dict(runner=digest(Path(__file__)), policies=len(policies), behaviors=len(classes),
                    search=digest(ROOT/'build/am_activation'), census=digest(census),
                    files={p.name: digest(p) for p in sorted(dst.iterdir())})
    (dst/'audit.json').write_text(json.dumps(manifest, indent=2)+'\n')
    print('Audit passed', len(rows), 'archives')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination', type=Path)
    run(parser.parse_args().destination)

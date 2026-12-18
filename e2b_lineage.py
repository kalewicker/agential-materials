"""E2B-019. Follow every passing birth in the E2B-017 archives."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

from e2b_census import check
from e2b_retention import (HASHES, MODES, PASS, ROOT, WEIGHTS, assignments, checked,
                           classify, csv_output, digest, keys, panel, require, winner)

INPUTS = {k: HASHES[k] for k in ('births.txt', 'assignments.txt')}
INPUTS.update({
    'counts.txt': '5e72677f1757050bc687b25199a46b3a086183bca2f83f7800a3b73f639b787c',
    'streams.csv': 'e3c8e88238b9400216605efb4fda89d4e455b12ecf007af790f5da8815788870',
})
STATES = ('none', 'present', 'extinct', 'loss')


def policies(path):
    rates = {}
    with path.open() as f:
        for line in f:
            c = int(line.split()[2])
            rates[c] = check(('C', 'X', c), line) >= PASS
    require(len(rates) == 35825, 'policy coverage')
    return rates


def read_tree(f, start, blocked):
    tree = []
    for t in range(13):
        pop = []
        for i in range(64):
            bank, arm, branch, g, j, p, c, hits = map(int, f.readline().split())
            require((bank, arm, branch, g, j) == (3212, 1, 10, t+1, i), 'birth order')
            require(0 <= p < 64 and (not blocked or hits == 64), 'parent or clamp')
            if not t:
                require(c == start and hits == 64, 'initial clone')
            elif i < 2:
                require(tree[-1][p][1:] == (c, hits), 'elite copy')
            pop.append((p, c, hits))
        tree.append(pop)
    return tree


def trace(parents, passing):
    # Root IDs are birth positions, even when two births have identical codes.
    roots = {(t, i) for t, indices in enumerate(passing) for i in indices if t and i >= 2}
    end = len(parents)-1
    require(len(passing) == end+1 and not passing[0], 'invalid start')
    paths = {r: [] for r in roots}
    prev = [set() for _ in parents[0]]
    for t in range(1, end+1):
        current = []
        for i, p in enumerate(parents[t]):
            require(0 <= p < len(prev), 'bad parent')
            ids = prev[p].copy()
            if (t, i) in roots:
                ids.add((t, i))
            require(i not in passing[t] or ids, 'unrooted pass')
            current.append(ids)
        if roots:
            # Independently walk back from each member, checking all nested roots.
            for i, ids in enumerate(current):
                back = set()
                j = i
                for u in range(t, 0, -1):
                    if (u, j) in roots:
                        back.add((u, j))
                    j = parents[u][j]
                require(back == ids, 'ancestry mismatch')
            for r in roots:
                if r[0] <= t:
                    members = {i for i, ids in enumerate(current) if r in ids}
                    paths[r].append((len(members), len(members & passing[t])))
        prev = current

    details = []
    for (t, i), path in sorted(paths.items()):
        gap = next((t+k for k, (_, n) in enumerate(path) if not n), None)
        extinct = next((t+k for k, (n, _) in enumerate(path) if not n), None)
        recovered = next((t+k for k, (_, n) in enumerate(path)
                          if gap is not None and t+k > gap and n), None)
        details.append(dict(birth=t, index=i, children=path[1][0] if t < end else '',
                            first_gap=gap or '', extinction=extinct or '', recovery=recovered or '',
                            descendants=path[-1][0], passing_descendants=path[-1][1]))
    survivors = sum(bool(ids) for ids in prev)
    state = ('none' if not roots else 'present' if passing[end] else
             'loss' if survivors else 'extinct')
    first = min((t for t, _ in roots), default=end)
    gap = next((t for t in range(first+1, end+1) if not passing[t]), '')
    last = max((t for t, pop in enumerate(passing) if pop), default=0)
    absent = state in ('loss', 'extinct')
    summary = dict(outcome=state, roots=len(roots), descendants=survivors,
                   first_empty=gap, sustained_empty=last+1 if absent else '',
                   childless=int(all(r['children'] == 0 for r in details)) if absent else '')
    return summary, details


def inspect(tree, rates, j, ref):
    passing = [set()] + [{i for i, (_, c, _) in enumerate(pop) if rates[keys(c)[j]]}
                         for pop in tree[1:]]
    indices = [(t-1)*62+i-2 for t in range(1, 13) for i in sorted(passing[t]) if i >= 2]
    hits = [h for _, _, h in tree[-1]]
    best = winner(tree[-1])
    obs = classify(indices, passing[-1], hits)
    obs.update(winner_index=best, training_hits=hits[best])
    require(all(str(v) == ref[k] for k, v in obs.items()), '018 readout drift')
    summary, details = trace([[p for p, _, _ in pop] for pop in tree], passing)
    require(summary['roots'] == len(indices) and
            (summary['outcome'] in ('loss', 'extinct')) == (ref['state'] == 'absent'),
            'absence drift')
    return dict(state=ref['state'], first_round=ref['first_round'], **summary), details


def census(paths, jobs):
    rates = policies(paths['counts.txt'])
    rows, roots = [], []
    with paths['births.txt'].open() as f, paths['streams.csv'].open() as prior:
        refs = csv.DictReader(prior)
        for seed, s, b, w, start in jobs:
            tree = read_tree(f, start, b)
            if w == -3:
                controls = {}
            for j, score in enumerate(WEIGHTS):
                meta = dict(seed=seed, stream=s, mode=MODES[b], training=w, score=score)
                ref = next(refs)
                require(all(str(v) == ref[k] for k, v in meta.items()), 'readout order')
                summary, details = inspect(tree, rates, j, ref)
                if b:
                    if w == -3:
                        controls[j] = summary, details
                    else:
                        require(controls[j] == (summary, details), 'blocked ancestry')
                rows.append(dict(**meta, **summary))
                roots.extend(dict(**meta, **r) for r in details)
        require(not f.read() and next(refs, None) is None, 'extra input')
    require(len(rows) == 8192 and sum(r['roots'] for r in rows) == len(roots), 'coverage')
    return rows, roots


def totals(rows, n):
    c = Counter(r['outcome'] for r in rows)
    require(sum(c[s] for s in STATES) == n, 'denominator')
    return dict(n=n, **{s: c[s] for s in STATES},
                childless=sum(r['childless'] or 0 for r in rows))


def summarize(rows, founders):
    groups, details = [], []
    by_group = defaultdict(list)
    index = {}
    for r in rows:
        k = r['mode'], r['training'], r['score']
        by_group[k].append(r)
        index[k + (r['stream'],)] = r
    require(len(index) == 8192, 'duplicate streams')
    for mode, w, score in product(MODES, WEIGHTS, WEIGHTS):
        group = by_group[mode, w, score]
        meta = dict(mode=mode, training=w, score=score)
        groups.append(dict(**meta, **totals(group, 1024)))
        for seed in founders:
            subset = [r for r in group if r['seed'] == seed]
            details.append(dict(**meta, seed=seed, **totals(subset, 32)))
    pairs = []
    for r in by_group['ordinary', -1, -3]:
        s = r['stream']
        other = index['ordinary', -3, -3, s]
        control = index['restored', -1, -3, s]
        pairs.append(dict(seed=r['seed'], stream=s, ordinary=r['outcome'],
                          restored=control['outcome'], minus3_state=other['state'],
                          winner_absence=int(other['state'] == 'winner' and r['state'] == 'absent')))
    require(sum(p['winner_absence'] for p in pairs) == 12, 'paired subset')
    return groups, details, pairs


def run(source, scores, dst):
    paths = {'births.txt': source/'births.txt', 'assignments.txt': source/'assignments.txt',
             'counts.txt': scores/'counts.txt', 'streams.csv': ROOT/'reports/e2b-018-streams.csv'}
    for name, path in paths.items():
        checked(path, INPUTS[name])
    founders = panel()
    jobs = list(assignments(founders))
    require(len(jobs) == 4096 and paths['assignments.txt'].read_text() ==
            ''.join(f'{s} {b} {c}\n' for _, s, b, _, c in jobs), 'assignments')
    dst.mkdir(parents=True)
    rows, roots = census(paths, jobs)
    groups, details, pairs = summarize(rows, founders)
    for name, records in [('groups', groups), ('founders', details), ('pairs', pairs),
                          ('streams', rows), ('roots', roots)]:
        csv_output(dst/(name+'.csv'), records)
    audit = dict(inputs=INPUTS, runner=digest(Path(__file__)),
                 files={p.name: digest(p) for p in sorted(dst.iterdir())})
    (dst/'audit.json').write_text(json.dumps(audit, indent=2)+'\n')
    print('Audit passed', len(rows), 'readouts', len(roots), 'root records')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination', type=Path)
    parser.add_argument('--source', type=Path, default=ROOT/'runs/e2b-017')
    parser.add_argument('--scores', type=Path, default=ROOT/'runs/e2b-018')
    args = parser.parse_args()
    run(args.source, args.scores, args.destination)

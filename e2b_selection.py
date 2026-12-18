"""E2B-020. Reconstruct selection opportunities for frozen E2B-019 lineages."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from itertools import groupby, product
from pathlib import Path

from e2b_lineage import (INPUTS, MODES, ROOT, WEIGHTS, assignments, checked, csv_output,
                         digest, panel, read_tree, require)
from e2b_schedules import Random, mutate, tape

HASHES = {k: INPUTS[k] for k in ('births.txt', 'assignments.txt')}
HASHES.update({
    'streams.csv': 'ef36d68081d806f80392bc6b5f21c071089e8596edf0ceb8a88ec0a748b9bb48',
    'roots.csv': '9d7b73507e447408e5bd01227f9f732aea3d77a90301a2f822180f25593349bd',
})


def schedule(stream, start):
    # Mutation draw counts are independent of genotype, including reflected steps.
    rng = Random(tape(3212, 1, 0, stream))
    rounds = []
    for _ in range(12):
        draws = []
        for _ in range(62):
            draws.append(tuple(rng.below(64) for _ in range(3)))
            mutate(start, rng)
        rounds.append(draws)
    return rounds


def verify(hits, draws, parents):
    rank = lambda i: (-hits[i], i)
    elite = sorted(range(len(hits)), key=rank)[:2]
    require(parents == elite + [min(d, key=rank) for d in draws], 'selection mismatch')


def decision(members, hits, draws, parents):
    children = {i for i, p in enumerate(parents) if p in members}
    elite = len(children & {0, 1})
    exclusion = '' if elite else ('tie' if max(hits[i] for i in members) ==
                                  hits[parents[1]] else 'strict')
    wins = strict = ties = 0
    for d, p in zip(draws, parents[2:]):
        sampled = members.intersection(d)
        if not sampled:
            continue
        if p in members:
            wins += 1
        elif hits[p] > max(hits[i] for i in sampled):
            strict += 1
        else:
            ties += 1
    require(len(children) == elite+wins, 'offspring accounting')
    result = ('reproduced' if children else 'mixed' if strict and ties else
              'strict' if strict else 'tie' if ties else 'unexposed')
    return children, dict(members=len(members), elite=elite, exclusion=exclusion,
                          exposed=wins+strict+ties, wins=wins, strict=strict, ties=ties,
                          children=len(children), result=result)


def follow(roots, hits, draws, parents):
    # Track each root separately and a deduplicated union for the last extinction.
    end = len(draws)
    history = []
    union = [set() for _ in range(end+1)]
    for (birth, i), ref in sorted(roots.items()):
        members = {i}
        union[birth].add(i)
        extinct = child_count = ''
        for t in range(birth, end):
            members, info = decision(members, hits[t], draws[t], parents[t+1])
            history.append(dict(birth=birth, index=i, birth_hits=hits[birth][i],
                                child_round=t+1, **info))
            if t == birth:
                child_count = len(members)
            union[t+1].update(members)
            if not members:
                extinct = t+1
                break
        require((str(child_count), str(extinct), str(len(members))) ==
                (ref['children'], ref['extinction'], ref['descendants']), 'root drift')
    last = {}
    if roots and not union[end]:
        t = max(j for j, ids in enumerate(union) if ids)
        children, info = decision(union[t], hits[t], draws[t], parents[t+1])
        require(not children, 'terminal union survived')
        last = dict(extinction=t+1, **info)
    return history, last, len(union[end])


def load_prior():
    refs, roots = {}, defaultdict(dict)
    for name in ('streams.csv', 'roots.csv'):
        path = checked(ROOT/'reports'/('e2b-019-'+name), HASHES[name])
        with path.open() as f:
            for r in csv.DictReader(f):
                k = int(r['stream']), r['mode'], int(r['training']), int(r['score'])
                if name == 'streams.csv':
                    refs[k] = r
                else:
                    roots[k][int(r['birth']), int(r['index'])] = r
    require(len(refs) == 8192 and sum(map(len, roots.values())) == 4706, '019 coverage')
    return refs, roots


def compare(meta, ordinary, restored, roots, refs):
    s, w, score = meta['stream'], meta['training'], meta['score']
    def split(field):
        return next(((t, i) for t, pops in enumerate(zip(ordinary, restored))
                     for i, (a, b) in enumerate(zip(*pops)) if a[field] != b[field]), None)
    row = dict(meta)
    parent, code, hits = split(0), split(1), split(2)
    require(not parent or (hits and hits[0] < parent[0]), 'parent before score')
    require(not code or (parent and parent <= code), 'genome before parent')
    def location(label, loc):
        row[label+'_round'], row[label+'_index'] = loc or ('', '')
    for name, loc in [('parent', parent), ('genome', code), ('hits', hits)]:
        location(name, loc)
    firsts = []
    for mode, tree in zip(MODES, (ordinary, restored)):
        k = s, mode, w, score
        first = min(roots[k], default=None)
        location(mode, first)
        row[mode] = refs[k]['outcome']
        row[mode+'_hits'] = tree[first[0]][first[1]][2] if first else ''
        row[mode+'_children'] = roots[k][first]['children'] if first else ''
        row[mode+'_split'] = ('' if not first else 'never' if not parent else
                              'before' if parent < first else 'at' if parent == first else 'after')
        firsts.append(first)
    a, b = firsts
    row['shared_birth'] = int(bool(a and a == b and
                                   ordinary[a[0]][a[1]][:2] == restored[b[0]][b[1]][:2]))
    return row


def run(source, dst):
    refs, roots = load_prior()
    jobs = list(assignments(panel()))
    raw = checked(source/'births.txt', HASHES['births.txt'])
    plan = checked(source/'assignments.txt', HASHES['assignments.txt'])
    require(plan.read_text() == ''.join(f'{s} {b} {c}\n' for _, s, b, _, c in jobs), 'order')
    dst.mkdir(parents=True)
    transitions, terminal, pairs, rows = [], [], [], []
    with raw.open() as f:
        for (seed, s), group in groupby(jobs, key=lambda x: x[:2]):
            trees, control = {}, {}
            for _, _, b, w, start in group:
                if not trees:
                    draws = schedule(s, start)
                tree = read_tree(f, start, b)
                trees[b, w] = tree
                hits = [[h for _, _, h in pop] for pop in tree]
                parents = [[p for p, _, _ in pop] for pop in tree]
                for t, d in enumerate(draws):
                    verify(hits[t], d, parents[t+1])
                for score in WEIGHTS:
                    k = s, MODES[b], w, score
                    ref = refs[k]
                    meta = dict(seed=seed, stream=s, mode=MODES[b], training=w, score=score)
                    events, last, survivors = follow(roots[k], hits, draws, parents)
                    require(int(ref['seed']) == seed and int(ref['roots']) == len(roots[k])
                            and survivors == int(ref['descendants']) and
                            bool(last) == (ref['outcome'] == 'extinct'), 'archive drift')
                    if b:
                        if w == -3:
                            control[score] = events, last
                        else:
                            require(control[score] == (events, last), 'blocked drift')
                    transitions.extend(dict(**meta, **event) for event in events)
                    if last:
                        terminal.append(dict(**meta, childless=ref['childless'], **last))
                    c = Counter(e['result'] for e in events if e['birth']+1 == e['child_round'])
                    censored = sum(t == 12 for t, i in roots[k])
                    require(sum(c.values())+censored == len(roots[k]), 'first transition count')
                    rows.append(dict(**meta, outcome=ref['outcome'], roots=len(roots[k]),
                                     censored=censored, reproduced=c['reproduced'],
                                     unexposed=c['unexposed'], tie=c['tie'], strict=c['strict'],
                                     mixed=c['mixed'], terminal=last.get('result', '')))
            for w, score in product(WEIGHTS, repeat=2):
                pairs.append(compare(dict(seed=seed, stream=s, training=w, score=score),
                                     trees[0, w], trees[1, w], roots, refs))
        require(not f.read(), 'trailing archive')
    require(len(rows) == 8192 and len(pairs) == 4096 and len(terminal) == 44 and
            sum(p['training'] == -1 and p['score'] == -3 and p['ordinary'] == 'present'
                and p['restored'] == 'extinct' for p in pairs) == 4, 'panel coverage')
    groups = []
    for mode, w, score in product(MODES, WEIGHTS, WEIGHTS):
        subset = [r for r in rows if (r['mode'], r['training'], r['score']) == (mode, w, score)]
        require(len(subset) == 1024, 'denominator')
        fields = ('unexposed', 'tie', 'strict', 'mixed')
        counts = {k: sum(r[k] for r in subset) for k in ('roots', 'censored', 'reproduced', *fields)}
        counts.update({'terminal_'+k: sum(r['terminal'] == k for r in subset) for k in fields})
        groups.append(dict(mode=mode, training=w, score=score, archives=len(subset), **counts))
    for name, data in [('groups', groups), ('streams', rows), ('transitions', transitions),
                       ('terminal', terminal), ('pairs', pairs)]:
        csv_output(dst/(name+'.csv'), data)
    audit = dict(inputs=HASHES, runner=digest(Path(__file__)),
                 files={p.name: digest(p) for p in sorted(dst.iterdir())})
    (dst/'audit.json').write_text(json.dumps(audit, indent=2)+'\n')
    print('Audit passed', len(rows), 'readouts', len(transitions), 'lineage transitions')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination', type=Path)
    parser.add_argument('--source', type=Path, default=ROOT/'runs/e2b-017')
    args = parser.parse_args()
    run(args.source, args.destination)

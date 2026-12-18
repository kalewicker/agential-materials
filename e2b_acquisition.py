"""E2B-029. Replay the fixed panel, score direct ancestry and assess feasibility."""
import argparse
import json
import random
import statistics
import subprocess
from functools import lru_cache
from itertools import product
from math import sqrt
from pathlib import Path
from typing import NamedTuple

from e2b_audit import decode, require, score, tape
from e2b_inheritance import ROOT, Random, csv_output, digest, mutate, pack

SEEDS = range(4101, 4125)
TRAIN = tuple(product((2, 3), (1, 2)))
HELD = tuple(product((1, 4, 5), (0, 3)))
TASKS = 'VP'
STAGES = ('early', 'late')


@lru_cache(65536)
def active(code):
    mask, weights = decode(code)
    return tuple(w if mask & (1 << j) else 0 for j, w in enumerate(weights))


@lru_cache(1024)
def scenarios(seed, held):
    return tuple((length, length + wait, tuple(tape(seed, 29, held, 2*k+i) >> 32
                  for i in range(2))) for k, (length, wait) in enumerate(HELD if held else TRAIN))


@lru_cache(65536)
def evaluate(weights, slow, seed, rule, held, clamp=False, reset=False):
    # Exact dyadic arithmetic in binary64. Share the prefix up to the first
    # delivery, then branch on the two receipts and the sign of the blockage.
    a, feedback, avoid, flip, bias, memory, noise, token = weights
    cells = []
    for length, first, backgrounds in scenarios(seed, held):
        hits = 0
        for initial, bits in zip((-1, 1), backgrounds):
            base = [bias + (noise if bits >> t & 1 else -noise) for t in range(first+4)]
            for sign in (-1, 1):
                gate, trace = initial, 0
                for t in range(first+1):
                    if reset and t == length:
                        gate = 1
                    cue = sign if t < length else 0
                    trace = 0 if clamp else .75*trace + .25*cue
                    drive = base[t] + a*cue + feedback*gate + memory*(trace if slow else cue)
                    gate = 1 if drive + token*(t == first) >= 0 else -1
                if gate != sign:
                    continue
                if rule == 1:
                    hits += 1
                    continue
                z = memory*trace if slow else 0
                u = base[first+1] + .75*z
                v = base[first+2] + .75**2*z
                w = base[first+3] + .75**3*z + token
                for p in (0, 1):
                    g1 = 1 if u + (feedback+flip*p)*gate >= 0 else -1
                    for q in (0, 1):
                        for h in (-1, 1):
                            g2 = 1 if v + (feedback+flip*q)*g1 + avoid*h >= 0 else -1
                            delivered = 1 if w + feedback*g2 >= 0 else -1
                            target = -h if rule == 2 else sign * (-1)**(p+q)
                            hits += delivered == target
        cells.append(hits)
    return tuple(cells)


class Member(NamedTuple):
    parent: int
    code: int
    fitness: int
    priority: int
    cells: tuple

    @property
    def passed(self):
        return min(self.cells) >= 26


def rank(row):
    return -row.fitness, row.priority


def replay(log, key, start):
    seed, slow, stage, rule, frozen = key
    stream = (0, 1, 10, 12)[rule]
    draws = Random(tape(seed, slow, 0, stream))
    ties = Random(tape(seed, slow+2, 0, stream))
    tree = []
    for t in range(1, (36 if slow else 40)+1):
        priorities = list(range(64))
        for j in range(63, 0, -1):
            k = ties.below(j+1)
            priorities[j], priorities[k] = priorities[k], priorities[j]
        if tree:
            prev = tree[-1]
            order = lambda j: rank(prev[j])
            elite = sorted(range(64), key=order)[:2]
        gen = []
        for i in range(64):
            row = list(map(int, log.readline().split()))
            require(row[:7] == [*key, t, i], 'truncated or reordered birth')
            parent, code = 0, start[i]
            if tree:
                parent = elite[i] if i < 2 else min((draws.below(64) for _ in range(3)), key=order)
                code = prev[parent].code
                if i >= 2 and not frozen:
                    code = mutate(code, draws)
            fit = (sum(evaluate(active(code), slow, seed, rule, 0)) if rule else
                   score(code, slow, seed, 0, 0))
            cells = evaluate(active(code), slow, seed, rule, 1) if rule >= 2 else ()
            member = Member(parent, code, fit, priorities[i], cells)
            require(row[7:] == [parent, code, fit, priorities[i], *cells],
                    f'genotype, priority or evaluation mismatch {key} {t} {i}')
            gen.append(member)
        tree.append(gen)
    return tree


def fate(tree):
    # Mark all descendants of passing proposals, even if they later fail.
    marked = [False]*64
    first = 0
    for t, gen in enumerate(tree[1:], 2):
        marked = [marked[m.parent] or (i >= 2 and m.passed) for i, m in enumerate(gen)]
        if not first and any(marked):
            first = t
    final = tree[-1]
    winner = min(final, key=rank)
    passing = [m for m in final if m.passed]
    if tree[0][0].passed:
        label = 'entry'
    elif not first:
        require(not passing, 'unexplained final pass')
        label = 'absent'
    elif winner.passed:
        label = 'winner'
    elif passing:
        label = 'tie' if max(m.fitness for m in passing) == winner.fitness else 'lower'
    else:
        label = 'descendants_failed' if any(marked) else 'extinct'
    return dict(first_discovery=first, final_passing=len(passing),
                passing_line_descendants=sum(marked), fate=label)


def checkpoints(probes, key, tree, meta):
    seed, slow, _, rule, _ = key
    end = len(tree)
    path = []
    pos = min(range(64), key=lambda i: rank(tree[-1][i]))
    snapshots = []
    for t in range(end, 0, -1):
        m = tree[t-1][pos]
        path.append(pos)
        if t in (1, end//2, 3*end//4, end):
            anchors = [score(m.code, slow, seed, task, 1) for task in (5, 6)]
            clamped = evaluate(active(m.code), slow, seed, rule, 1, True)
            delayed = sum(evaluate(active(m.code), slow, seed, 1, 1))
            require(list(map(int, probes.readline().split())) ==
                    [*key, t, pos, m.code, *anchors, *clamped, delayed], 'direct ancestor or probe')
            require(slow or m.cells == clamped, 'trace clamp changed B')
            snapshots.append(dict(**meta, generation=t, slot=pos, code=m.code, train=m.fitness,
                                  hits=sum(m.cells), worst=min(m.cells), passed=int(m.passed),
                                  maintain=anchors[0], repair=anchors[1], anchors=int(min(anchors)>=26),
                                  delayed=delayed, clamp_hits=sum(clamped), clamp_worst=min(clamped),
                                  **{f'cell{k}': v for k, v in enumerate(m.cells)}))
        pos = m.parent
    path.reverse()
    return snapshots[::-1], path


def classify(snapshots, path):
    entry, half, three, final = snapshots
    end = len(path)
    require([s['generation'] for s in snapshots] == [1, end//2, 3*end//4, end], 'work checkpoints')
    clear = entry['hits'] <= 115
    changed = entry['code'] != half['code']
    held = clear and entry['anchors'] and all(s['passed'] and s['anchors'] for s in snapshots[1:])
    retained = held and changed
    follow = [path[end//2:3*end//4], path[3*end//4:]]
    require(all(len(interval) == end//4 > 0 for interval in follow), 'no follow-up births')
    elites = [sum(i < 2 for i in interval) for interval in follow]
    return dict(founder=entry['code'], winner=final['code'], entry=entry['passed'],
                clear=int(clear), ambiguous=int(not clear and not entry['passed']),
                entry_anchors=entry['anchors'], entry_d=entry['delayed'], final=final['passed'],
                final_anchors=final['anchors'], final_d=final['delayed'],
                clamp_loss=int(final['passed'] and final['clamp_worst'] < 26),
                changed_half=int(changed), behavioral=int(held), retained=int(retained),
                births_per_interval=end//4, elite1=elites[0], elite2=elites[1],
                nonelite_retained=int(retained and max(elites) < end//4))


def audit(dst, seeds):
    rows, snapshots = [], []
    work = records = diagnostics = 0
    with (dst/'births.txt').open() as log, (dst/'probes.txt').open() as probes:
        for seed in seeds:
            rng = Random(seed)
            initial = [pack(rng.below(256), [rng.below(15)-7 for _ in range(8)]) for _ in range(64)]
            for slow in (0, 1):
                start = initial
                price = 216+24*slow
                count = 64*(36 if slow else 40)
                for stage in (0, 1):
                    history = replay(log, (seed, slow, stage, stage, 0), start)
                    start = [m.code for m in history[-1]]
                    founder = min(history[-1], key=rank)
                    work += count*price*(8 if not stage else 16)
                    records += count
                    for rule, frozen in product((2, 3), (0, 1)):
                        key = seed, slow, stage, rule, frozen
                        meta = dict(seed=seed, arm='BC'[slow], stage=STAGES[stage],
                                    task=TASKS[rule-2], frozen=frozen)
                        tree = replay(log, key, [founder.code]*64)
                        checks, path = checkpoints(probes, key, tree, meta)
                        outcome = classify(checks, path)
                        if frozen:
                            require(all(s['code'] == founder.code and s['hits'] == checks[0]['hits']
                                        for s in checks), 'frozen drift')
                        rows.append(dict(**meta, history_hits=founder.fitness,
                                         evaluations=count, proposals=0 if frozen else (len(tree)-1)*62,
                                         work=count*128*price, **outcome, **fate(tree)))
                        snapshots.extend(checks)
                        records += count
                        work += count*128*price
                        diagnostics += price*(count*192 + 4*(64+24+192))
            print('Replayed block', seed, flush=True)
        require(not log.read() and not probes.read(), 'extra records')
    require(records == len(seeds)*48640 and work == len(seeds)*1159004160 and
            sum(r['proposals'] for r in rows) == len(seeds)*18352, 'budget mismatch')
    return rows, snapshots, dict(records=records, work=work, diagnostics=diagnostics)


def contrasts(blocks):
    rng = random.Random(29029)
    fields = ('early', 'late', 'interaction', 'c_change')
    distributions = {k: [] for k in fields}
    for _ in range(10000):
        sample = rng.choices(blocks, k=len(blocks))
        for k in fields:
            distributions[k].append(sum(b[k] for b in sample)/len(sample))
    result = []
    for k in fields:
        draws = sorted(distributions[k])
        result.append(dict(contrast=k, estimate=statistics.mean(b[k] for b in blocks),
                           lower=draws[249], upper=draws[9749]))
    return result


def analyze(rows, seeds):
    index = {(r['seed'], r['arm'], r['stage'], r['task'], r['frozen']): r for r in rows}
    require(len(rows) == len(index) and set(index) ==
            set(product(seeds, 'BC', STAGES, TASKS, (0, 1))), 'panel slots')
    for key, r in index.items():
        if r['frozen']:
            continue
        frozen = index[(*key[:-1], 1)]
        require(all(r[k] == frozen[k] for k in ('founder','entry','clear','entry_d','entry_anchors')),
                'frozen pairing')
        require(r['entry']+r['clear']+r['ambiguous'] == 1 and
                (r['entry'] or r['final'] == (r['fate']=='winner')) and
                (not r['retained'] or (r['clear'] and r['final'] and r['entry_anchors'] and
                 r['final_anchors'] and r['changed_half'])), 'outcome partition')
    blocks = []
    for seed in seeds:
        yields = {}
        for stage, arm in product(STAGES, 'BC'):
            v, p = (index[seed, arm, stage, task, 0] for task in TASKS)
            require(v['founder'] == p['founder'] and v['entry_d'] == p['entry_d'], 'founder pairing')
            yields[stage+arm] = (v['retained'] + p['retained'])/2
        early = yields['earlyC']-yields['earlyB']
        late = yields['lateC']-yields['lateB']
        blocks.append(dict(seed=seed, **yields, early=early, late=late, interaction=late-early,
                           c_change=yields['lateC']-yields['earlyC']))
    groups = []
    for stage, arm, task in product(STAGES, 'BC', TASKS):
        group = [index[s, arm, stage, task, 0] for s in seeds]
        totals = {k: sum(r[k] for r in group) for k in
                  ('entry','clear','ambiguous','entry_anchors','final','final_anchors',
                   'retained','nonelite_retained','clamp_loss')}
        counts = {name: sum(r['fate'] == name for r in group) for name in
                  ('absent','extinct','descendants_failed','lower','tie','winner')}
        require(sum(counts.values())+totals['entry'] == len(group), 'fates')
        groups.append(dict(stage=stage, arm=arm, task=task, scheduled=len(group), **totals, **counts))
    gate = {}
    for stage, task in product(STAGES, TASKS):
        gate[stage+'_'+task+'_headroom'] = sum(
            all(index[s, a, stage, task, 0]['clear'] and index[s, a, stage, task, 0]['entry_anchors']
                for a in 'BC') for s in seeds)
    headroom = min(gate.values()) >= 12
    for arm in 'BC':
        gate['late_d_'+arm] = sum(index[s, arm, 'late', 'V', 0]['entry_d'] >= 20 for s in seeds)
    for task in TASKS:
        gate['retained_blocks_'+task] = len({r['seed'] for r in rows if not r['frozen']
                                            and r['task']==task and r['retained']})
    gate['frozen_acquisitions'] = sum(r['behavioral'] for r in rows if r['frozen'])
    gate['discordant_late'] = sum(b['late'] != 0 for b in blocks)
    sd = statistics.stdev(b['late'] for b in blocks) if len(blocks)>1 else 0
    gate['projected_half_width'] = 1.96*sd/sqrt(192)
    gate['feasible'] = int(headroom and min(gate['late_d_'+a] for a in 'BC') >= 12 and
                           min(gate['retained_blocks_'+t] for t in TASKS) >= 2 and
                           gate['frozen_acquisitions']==0 and gate['discordant_late'] >= 4
                           and 0 < gate['projected_half_width'] <= .05)
    return groups, blocks, gate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    dst = parser.parse_args().destination
    binary = ROOT/'build/am_acquisition'
    subprocess.run([binary, 'pilot', dst], check=True)
    rows, checks, ledger = audit(dst, SEEDS)
    groups, blocks, gate = analyze(rows, SEEDS)
    for name, data in [('slots', rows), ('checkpoints', checks), ('groups', groups),
                       ('blocks', blocks), ('contrasts', contrasts(blocks)), ('decision', [gate])]:
        csv_output(dst/(name+'.csv'), data)
    ledger.update(binary=digest(binary), births=digest(dst/'births.txt'), probes=digest(dst/'probes.txt'))
    (dst/'manifest.json').write_text(json.dumps(ledger, indent=2)+'\n')
    print(ledger, gate)


if __name__ == '__main__':
    main()

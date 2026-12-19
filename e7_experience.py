"""Run and verify the fixed E7-001 engineered association panel."""
import argparse
import json
import subprocess
from collections import Counter
from itertools import product
from pathlib import Path

from e2b_audit import require
from e2b_generalization import csv_output, digest

ROOT = Path(__file__).resolve().parent
MODELS = ('cue', 'L0-1', 'L2-1', 'L0-2', 'L2-2')
HISTORIES = ('informative', 'opposite', 'irrelevant', 'reset')
MAPS = ((-1,-1), (1,-1), (-1,1), (1,1))


def reference(target, reversal, order, delay, condition):
    last = MAPS[target]
    if condition == 1:
        last = tuple(-x for x in last)
    elif 2 <= condition <= 5:
        last = MAPS[condition-2]
    history = []
    for round_id, first in enumerate((order % 2, order // 2)):
        for cue in (first,1-first):
            outcome = last[cue]*(-1 if reversal and not round_id else 1)
            history.extend([1-cue, cue, outcome])
    return last, history+[0,0,0]*delay


def audit(source):
    hits, totals, ledger = Counter(), Counter(), Counter()
    for params in product(range(4), range(2), range(4), (1,9), range(7)):
        target, reversal, order, delay, condition = params
        last, history = reference(*params)
        label = 'irrelevant' if 2 <= condition <= 5 else {0:'informative', 1:'opposite', 6:'reset'}[condition]
        for query in (0,1):
            observed = []
            for model,name in enumerate(MODELS):
                row = list(map(int,source.readline().split()))
                require(row[:7]==[*params,query,model], 'missing or duplicate probe')
                x,y,action,answer,ticks,reset,work = row[7:14]
                require((x,y)==(1-query,query) and row[14:]==history, 'stimulus mismatch')
                require(ticks==4+delay and reset==(condition==6), 'timing or reset')
                require(work==(8*ticks+4 if model else 1), 'primitive ledger')
                # Closed-form predictions from the two associations for the queried cue.
                prediction = last[query]
                if reset or (reversal and model in (1,2)):
                    prediction = 1
                if not model:
                    prediction = 2*query-1
                require(action==prediction and answer==MAPS[target][query], 'action or target')
                observed.append(action)
                key = (name,reversal,delay,label)
                hits[key] += action==answer
                totals[key] += 1
                ledger.update(actions=1, history_ticks=ticks, reset_calls=reset, primitives=work)
            require(observed[1]==observed[2] and observed[3]==observed[4], 'memory mismatch')
    require(not source.read() and ledger['actions']==4480, 'wrong panel size')
    rows = []
    for key in product(MODELS, (0,1), (1,9), HISTORIES):
        model,rev,delay,label = key
        chance = model=='cue' or label in ('irrelevant','reset') or (rev and model.endswith('-1'))
        expected = .5 if chance else float(label=='informative')
        require(totals[key]==(128 if label=='irrelevant' else 32) and
                hits[key]==totals[key]*expected, 'control failure')
        rows.append(dict(controller=model, reversal=rev, delay=delay, history=label,
                         correct=hits[key], actions=totals[key], accuracy=hits[key]/totals[key]))
    return rows, dict(ledger)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    dst = parser.parse_args().destination
    dst.mkdir()
    raw = dst/'actions.txt'
    binary = ROOT/'build/am_experience'
    with raw.open('x') as f:
        subprocess.run([binary, 'panel'], stdout=f, check=True)
    with raw.open() as f:
        rows, ledger = audit(f)
    ledger.update(binary=digest(binary), raw=digest(raw))
    csv_output(dst/'groups.csv', rows)
    (dst/'manifest.json').write_text(json.dumps(ledger, indent=2)+'\n')
    print(ledger)


if __name__ == '__main__':
    main()

"""Post-pilot description of final training winners in E2B-002 search forks."""
import csv
from pathlib import Path
import sys

from e2b_audit import decode, require, winner


def summarize(path):
    with (path/'branches.csv').open() as f:
        branches = {(int(r['seed']), r['arm'], r['stage'], r['task']): r
                    for r in csv.DictReader(f) if r['mode']=='search'}
    trees = {}
    for line in (path/'births.txt').read_text().splitlines():
        seed, arm, stream, t, idx, parent, code, fit = map(int,line.split())
        if stream not in (10,12,14,16):
            continue
        key = seed, 'BC'[arm], 'early' if stream<14 else 'late', 'X' if stream in (10,14) else 'O'
        tree = trees.setdefault(key,[])
        if not idx:
            tree.append([])
        require(t==len(tree) and idx==len(tree[-1]), 'population order')
        tree[-1].append((parent,code,fit))
    require(trees.keys()==branches.keys() and len(trees)==48, 'incomplete panel')
    with (path/'lineages.csv').open('w',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['seed','arm','stage','task','entry_train','final_train','first_perfect',
                         'final_test','retained','founder','winner','trace_active_generations',
                         'cue','gate','obstruction','pulse_gate','bias','cue_channel','noise','token'])
        for key,tree in trees.items():
            idx = winner(tree[-1])
            lineage = []
            for population in reversed(tree):
                idx,code,fit = population[idx]
                mask,weights = decode(code)
                active = [v if mask>>j&1 else 0 for j,v in enumerate(weights)]
                lineage.append((code,fit,active))
            lineage.reverse()
            first = next((i for i,(_,fit,_) in enumerate(lineage,1) if fit==8),'')
            trace = sum(w[5]!=0 for _,_,w in lineage) if key[1]=='C' else ''
            row = branches[key]
            writer.writerow([*key,lineage[0][1],lineage[-1][1],first,row['final'],row['retained'],
                             lineage[0][0],lineage[-1][0],trace,*lineage[-1][2]])


if __name__=='__main__':
    summarize(Path(sys.argv[1]))

"""E2B-029 preflight on synthetic cases and seed 95 only."""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from e2b_acquisition import (Member, analyze, audit, classify, contrasts, digest, evaluate,
                             fate, require)


def reject(call):
    try:
        call()
    except ValueError:
        return
    raise AssertionError('corrupt input accepted')


for slow in (0, 1):
    trace = (0,0,0,0,0,1,0,0)
    memory = (3,1,0,0,0,0,0,0)
    require(sum(evaluate(trace, slow, 95, 1, 1, reset=True)) == (24 if slow else 12), 'reader')
    require(sum(evaluate(trace, slow, 95, 1, 1, True, True)) == 12, 'clamp')
    require(sum(evaluate(memory, slow, 95, 1, 1)) == 24 and
            sum(evaluate(memory, slow, 95, 1, 1, reset=True)) == 12, 'gate reset')
    for rule in (2, 3):
        weights = (3,1,-3,0,0,0,0,0) if rule==2 else (3,1,0,-3,0,0,0,0)
        for bank in (0, 1):
            require(min(evaluate(weights, slow, 95, rule, bank))==32 and
                    max(evaluate(weights, slow, 95, 5-rule, bank))==16, 'task separation')

miss = Member(0, 1, 90, 0, (25,)*6)
hit = Member(0, 2, 90, 1, (26,)*6)
base = [miss]*64
found = [miss,miss,hit]+[miss]*61
for name, last in [('absent', base), ('tie', found), ('lower', [miss,miss,hit._replace(fitness=89)]),
                   ('winner', [miss,miss,hit._replace(fitness=91)]),
                   ('descendants_failed', [miss._replace(parent=2)]), ('extinct', base)]:
    tree = [base, base if name=='absent' else found, last]
    require(fate(tree)['fate']==name, name)

checks = [dict(generation=t, hits=115 if t==1 else 156, passed=int(t!=1), anchors=1,
               code=int(t!=1), delayed=24, clamp_worst=16) for t in (1,20,30,40)]
result = classify(checks, [0]*40)
require(result['retained'] and not result['nonelite_retained'], 'elite births')
require(classify(checks, [2]*40)['nonelite_retained'], 'mutation opportunities')
for i, field, value in [(0,'hits',116), (1,'code',0), (2,'passed',0), (3,'anchors',0), (0,'anchors',0)]:
    changed = [dict(s) for s in checks]
    changed[i][field] = value
    require(not classify(changed, [2]*40)['retained'], 'retention threshold')

with tempfile.TemporaryDirectory() as tmp:
    dst = Path(tmp)/'fixture'
    command = [sys.argv[1], 'fixture', dst]
    subprocess.run(command, check=True)
    require(subprocess.run(command, capture_output=True).returncode != 0, 'overwrote evidence')
    duplicate = Path(tmp)/'replay'
    subprocess.run([*command[:2], duplicate], check=True)
    for name in ('births.txt','probes.txt'):
        require(digest(dst/name)==digest(duplicate/name), 'nonrepeatable fixture')
    rows, snaps, ledger = audit(dst, [95])
    groups, blocks, gate = analyze(rows, [95])
    require(len(snaps)==64 and len(groups)==8 and not gate['feasible']
            and ledger['diagnostics']==1702778880 and len(contrasts(blocks))==4, 'ledger')
    reject(lambda: analyze(rows[:-1], [95]))
    for name in ('probes.txt','births.txt'):
        path = dst/name
        original = path.read_bytes()
        line, rest = original.split(b'\n', 1)
        fields = line.split()
        fields[-1] = str(int(fields[-1])+1).encode()
        path.write_bytes(b' '.join(fields)+b'\n'+rest)
        reject(lambda: audit(dst, [95]))
        path.write_bytes(original)

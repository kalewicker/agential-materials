from pathlib import Path
import tempfile
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e2b_audit import audit

with tempfile.TemporaryDirectory() as d:
    a,b = (Path(d)/s for s in ('a','b'))
    for dst in (a,b):
        subprocess.run([sys.argv[1],dst,'test'],check=True)
    for name in ['births.txt','probes.txt']:
        assert (a/name).read_bytes()==(b/name).read_bytes()
    rows,n = audit(a,[97])
    assert len(rows)==16 and n==11*64*76
    assert all(row['entry']==row['final'] for row in rows if row['mode']=='frozen')
    assert subprocess.run([sys.argv[1],a,'test']).returncode!=0
    p = a/'probes.txt'
    p.write_text(p.read_text().rsplit(' ',1)[0]+' -1\n')
    try:
        audit(a,[97])
    except ValueError:
        pass
    else:
        raise RuntimeError('corruption accepted')

with tempfile.TemporaryDirectory() as d:
    a,b = (Path(d)/s for s in ('a','b'))
    for dst in (a,b):
        subprocess.run([sys.argv[1],dst,'test-002'],check=True)
    for name in ['births.txt','probes.txt','controls.txt']:
        assert (a/name).read_bytes()==(b/name).read_bytes()
    rows,n = audit(a,[98],revised=True)
    assert n==11*64*76 and len(rows)==16
    assert {r['task'] for r in rows}=={'X','O'}
    assert all(r['entry']==r['final'] for r in rows if r['mode']=='frozen')
    p = a/'controls.txt'
    lines = p.read_text().splitlines()
    fields = lines[0].split()
    fields[8] = '31'
    lines[0] = ' '.join(fields)
    p.write_text('\n'.join(lines)+'\n')
    try:
        audit(a,[98],revised=True)
    except ValueError as error:
        assert str(error)=='control mismatch'
    else:
        raise RuntimeError('bad controls accepted')

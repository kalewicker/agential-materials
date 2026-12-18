"""Synthetic E2B-017 checks outside the registered streams."""
import io
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from e2b_pinned import WEIGHTS, audit, common, evaluate, require
from e2b_schedules import pack


def code(w, mask=247):
    return pack(mask, [3, 1, 0, w, 0, 0, 0, 0])


jobs = [(0, 1030, b, w, code(w)) for b in (0, 1) for w in WEIGHTS]
requests = ''.join(f'{s} {b} {c}\n' for _, s, b, _, c in jobs)
raw = subprocess.check_output([sys.argv[1], 'pin'], input=requests, text=True)
archives, keys = audit(io.StringIO(raw), jobs)
require(archives[2][1:] == archives[3][1:], 'blocked mismatch')
lines = raw.splitlines()
fields = lines[66].split()
fields[-2] = str(int(fields[-2]) ^ (1 << 16))
lines[66] = ' '.join(fields)
try:
    audit(io.StringIO('\n'.join(lines)), jobs)
except ValueError as e:
    require('birth replay' in str(e), 'unexpected rejection')
else:
    raise AssertionError('accepted corrupted pulse weight')

tree = [[(0, code(-1, 255), 64)]*63 + [(0, code(-1), 128)]]*13
proposals, win, meta = common(tree)
require(meta['winner_index'] == 63 and meta['winner'] == code(-1), 'reranked')
with TemporaryDirectory() as tmp:
    rates = evaluate([('C', 'X', c) for c in (win, proposals[0])], sys.argv[2], Path(tmp))
    require(list(rates.values()) == [0.5, 1], 'mask or common score')

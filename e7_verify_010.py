"""Verify the published E7-010 static certificates from the public cues only."""
import csv
import hashlib
import json
import struct
from collections import Counter

from e7_capacity import REPORTS, N, chambers, count_by_rank, dot, check


def verify(book, rows, packed, hashes, histogram):
    patterns = {i for i in range(N) if (packed[i//8]>>(i%8))&1}
    check(len(packed)==N//8 and len(patterns)==count_by_rank(rows),'count')
    check(all(dot(r,[1<<(7-j) for j in range(8)])>0 for r in rows),'ties')
    weights = chambers(rows,8)
    check(set(weights)==patterns,'pattern list')
    sha = hashlib.sha256()
    for m,w in sorted(weights.items()):
        products = [sum(x*y for x,y in zip(w,row)) for row in rows]
        check(0 not in products and sum(1<<i for i,v in enumerate(products) if v>0)==m,
              'weight witness')
        sha.update((' '.join(map(str,[m,*w]))+'\n').encode())
    check(sha.hexdigest()==hashes[f'weights{book}.txt'],'weight digest')
    # Minimize over each independent bit in turn, breaking ties by mask.
    nearest = [(0,i) if i in patterns else (17,N) for i in range(N)]
    for j in range(16):
        for i in range(N):
            k = i^(1<<j)
            if i<k:
                (a,x),(b,y) = nearest[i],nearest[k]
                nearest[i] = min((a,x),(b+1,y))
                nearest[k] = min((b,y),(a+1,x))
    check(Counter(16-d for d,_ in nearest)==histogram,'distribution')
    data = b''.join(struct.pack('<H',m) for _,m in nearest)
    check(hashlib.sha256(data).hexdigest()==hashes[f'book{book}.bin'],'nearest masks')
    print('Verified book',book,'with',len(patterns),'strict patterns and',N,'optimal scores')


if __name__=='__main__':
    hashes = json.loads((REPORTS/'e7-010-decision.json').read_text())['hashes']
    with (REPORTS/'e7-009-cues.csv').open() as f:
        cues = list(csv.DictReader(f))
    with (REPORTS/'e7-010-distribution.csv').open() as f:
        dist = list(csv.DictReader(f))
    for b in ('1','2'):
        rows = [tuple(int(r[f'x{j}']) for j in range(8)) for r in cues if r['book']==b]
        packed = bytes.fromhex((REPORTS/f'e7-010-patterns{b}.hex').read_text())
        histogram = {int(r['best']):int(r['maps']) for r in dist
                     if r['book']==b and r['load']=='16'}
        verify(b,rows,packed,hashes,histogram)

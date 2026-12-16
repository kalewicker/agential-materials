"""Synthetic timing fixtures. No panel inputs."""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e2b_audit import require
from e2b_generalization import reference
from e2b_timing import verify, summarize, Q

for task in 'XO':
    for arm in 'BC':
        for weights in [(3,1,-6,-3,0,0,0,0),(0,0,0,0,0,0,1,0),
                        (1,-2,0,-4,-1,3,-2,1),(1,2,0,-4,0,7,0,0)]:
            code = 255
            for weight in weights:
                code = (code<<4)|(weight+7)
            row = dict(arm=arm,task=task,winner=code,final_train='0')
            raw = subprocess.check_output([sys.argv[1]],text=True,
                                          input=f"{int(arm=='C')} {task} {code}\n")
            grid,old,n = verify(row,raw)
            require(n*24==149230080,'outcome count')
            binary = (1<<(512 if task=='X' else 2048))-1
            for (d,s),bits in old.items():
                require(bits==reference(code,arm=='C',task,d,s)&binary,'old clock')
            metrics,flags = summarize(row,grid,[3,5]*4)
            if weights[0]==3:
                require(flags['robust'] and metrics['intact_success']==metrics['flip_harm']==1,
                        'gate memory')
            if weights[6]==1:
                require(flags['neither'] and metrics['intact_success']==Q(1,2 if task=='X' else 4),
                        'noise only')

for bad in (raw.split('\n',1)[1:], [raw.replace('1 0 0 ', '1 1 0 ',1)],
            [' '.join(raw.splitlines()[0].split()[:-1])+' 99\n'+raw.split('\n',1)[1]]):
    try:
        verify(row,bad[0])
    except ValueError:
        continue
    raise AssertionError('accepted corruption')

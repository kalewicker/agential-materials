"""Engineering fixtures only, independent of the 48 archived outcomes."""
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import e2b_generalization as experiment
from e2b_audit import score, require

binary = sys.argv[1]


def fixture(weights,arm,task):
    code = 255
    for v in weights:
        code = (code<<4) | (v+7)
    def replay(bank):
        return score(code,arm=='C',77,7 if task=='X' else 4,bank)
    return dict(seed='77',task=task,arm=arm,stage='early',winner=code,
                final_train=replay(0),final_test=replay(1)+replay(2))


for arm in 'BC':
    for task in 'XO':
        for w in [(3,1,-6,-3,0,0,0,0),(0,0,0,0,0,0,1,0),
                  (1,2,0,-4,0,7,0,0),(1,-2,0,-4,-1,3,-2,1)]:
            row = fixture(w,arm,task)
            raw = experiment.evaluate(binary,row)
            grid,banks,_ = experiment.verify(row,raw)
            summary = experiment.summarize(row,grid,banks)
            if w[0]==3:
                require(summary['UN']==1 and summary['US']==1,'positive')
            if w[6]==0:
                require(summary['tape_invariant'] and summary['tape_loss']==0,'noise dropout')
            if w[6]==1:
                require(summary['duration_invariant'] and not summary['tape_invariant'],'noise dependence')
            if w[6]==-2:
                lines = raw.splitlines()
                lines[2] = lines[2][:-1]+str(1-int(lines[2][-1]))
                try:
                    experiment.verify(row,'\n'.join(lines))
                except ValueError as exc:
                    require('independent mismatch' in str(exc),'wrong corruption response')
                else:
                    raise RuntimeError('silent clone corruption accepted')

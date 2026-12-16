"""Bounded P04 engineering run. Checkpoint only at complete network boundaries."""
import argparse
import hashlib
import json
import math
import matched
from pathlib import Path
import subprocess
import sys


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def atomic(path, data):
    tmp = path.with_suffix('.tmp')
    tmp.write_bytes(data)
    tmp.replace(path)


def schedule(config):
    if (set(config) != {'protocol','seed','cells','max_work'}
            or config['protocol'] not in ('e04a-p04-smoke-001', matched.PROTOCOL)
            or any(type(config[k]) is not int for k in ('seed','cells','max_work'))
            or config['cells'] != 32 or not 0 <= config['seed'] < 2**64
            or not 0 < config['max_work'] < 2**64):
        raise ValueError('invalid smoke configuration')
    def key(i):
        return digest(f"e04a/{config['seed']}/{i}".encode())
    return [(i, int(key(i)[16:32],16)) for i in sorted(range(32),key=key)]


def charges(i, extended=False):
    ticks = 192+8+72+6*(12*28+11*32+64+128+3*8)
    if extended:
        ticks = 264+4*8+(7+2*3*2)*(12*28+11*32+64+128+4*8)
    nodes = ticks * (4 << (i//8))
    edges = nodes * (2+2*((i//4)%2))
    return dict(ticks=ticks, nodes=nodes, edges=edges, ports=2*ticks,
                work=edges+2*nodes+2*ticks)


def audit(row, cell, seed, extended=False):
    expected = dict(cell=cell, seed=seed, **charges(cell, extended))
    if any(row[k]!=v for k,v in expected.items()):
        raise ValueError('wrong schedule or work')
    if extended:
        return matched.evaluate(row)
    histories = row['traces']
    if len(histories)!=6 or any(len(h)!=3 or len({t[0] for t in h})!=1 for h in histories):
        raise ValueError('incomplete or unpaired clones')
    def score(t):
        if len(t)!=9 or any(not math.isfinite(y) or abs(y)>1 for y in t):
            raise ValueError('invalid response trace')
        return math.fsum(y-t[0] for y in t[1:])/16
    pre = score(row['pre'])
    values = [[score(t) for t in h] for h in histories]
    return (values[0][0]-pre)-(values[1][0]-pre)


def save(dst, state):
    data = encode(state)
    atomic(dst/'checkpoint.json', encode(dict(state=state, sha256=digest(data))))


def load(dst, manifest):
    envelope = json.loads((dst/'checkpoint.json').read_bytes())
    state = envelope['state']
    if (digest(encode(state))!=envelope['sha256'] or state['manifest']!=manifest
            or (dst/'manifest.json').read_bytes()!=encode(manifest)):
        raise ValueError('checkpoint or manifest mismatch')
    return state


def run(dst, binary, cfg, resume=False, stop=32):
    schedule_rows = schedule(cfg)
    extended = cfg['protocol'] == matched.PROTOCOL
    if not 1 <= stop <= 32:
        raise ValueError('invalid stop')
    manifest = dict(schema=1, config=cfg, binary=digest(binary.read_bytes()),
                    runner=digest(Path(__file__).read_bytes()))
    if extended:
        manifest['scorer'] = digest(Path(matched.__file__).read_bytes())
    if resume:
        state = load(dst, manifest)
    else:
        dst.mkdir(parents=True,exist_ok=False)
        atomic(dst/'manifest.json',encode(manifest))
        state = dict(manifest=manifest, rows=[], used=0)
        save(dst,state)
    rows = state['rows']
    if len(rows)>stop or state['used']!=sum(r['work'] for r in rows):
        raise ValueError('invalid checkpoint cursor or ledger')
    for index,row in enumerate(rows):
        audit(row,*schedule_rows[index],extended)
    cap = cfg['max_work']
    if sum(charges(i,extended)['work'] for i,_ in schedule_rows)>cap:
        raise ValueError('insufficient budget for complete set')
    for cell,seed in schedule_rows[len(rows):stop]:
        cmd = [binary,str(cell),str(seed),str(cap-state['used'])]
        if extended:
            cmd.append('--matched')
        row = json.loads(subprocess.check_output(cmd))
        audit(row,cell,seed,extended)
        rows.append(row)
        state['used'] += row['work']
        save(dst,state)
    if stop<32:
        return
    # Reconcile from the final on-disk snapshot before publishing any scores.
    saved = load(dst,manifest)
    if len(saved['rows'])!=32 or saved['used']!=sum(charges(i,extended)['work'] for i in range(32)):
        raise ValueError('ledger mismatch')
    scores = [(cell,audit(row,cell,seed,extended)) for (cell,seed),row in zip(schedule_rows,saved['rows'])]
    raw = b''.join(encode(row)+b'\n' for row in saved['rows'])
    atomic(dst/'trials.jsonl',raw)
    if extended:
        summaries = [result for _,result in scores]
        atomic(dst/'scores.json',encode(summaries))
        atomic(dst/'report.md',matched.report(summaries,saved['used'],cap,digest(raw)))
        return
    lines = ['# E04A · P04 engineering smoke', '',
             'One network per parameter combination. This checks the assay and budget only.',
             '', f"All 32 control sets completed. Charged {saved['used']:,} of {cap:,} provisional work units.",
             f"Pairing contrasts at or above 0.10 occurred in {sum(x>=.1 for _,x in scores)} of 32 cases.",
             'Cue specificity and population prevalence remain untested.',
             '', f"Raw SHA-256 `{digest(raw)}`", '',
             '| Cell | Nodes | Indegree | Gain | Pairing contrast |',
             '|---:|---:|---:|---:|---:|']
    for i,x in sorted(scores):
        lines.append(f'| {i} | {4<<(i//8)} | {2+2*((i//4)%2)} | {.5*(1<<(i%4)):g} | {x:.8g} |')
    atomic(dst/'report.md', ('\n'.join(lines)+'\n').encode())


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--config',type=Path,default=Path('configs/smoke.json'))
    parser.add_argument('--binary',type=Path,default=Path('build/am_screen'))
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--stop-after',type=int,default=32)
    a = parser.parse_args()
    try:
        run(a.directory,a.binary.resolve(),json.loads(a.config.read_bytes()),a.resume,a.stop_after)
    except (ValueError,OSError,KeyError,subprocess.CalledProcessError) as error:
        sys.exit(str(error))

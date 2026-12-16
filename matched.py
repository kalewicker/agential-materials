"""P04 engineering controls. Scores use complete, branch-matched probe sets."""
import math

PROTOCOL = 'e04a-p04-matched-002'


def responses(group):
    if len(group) != 4 or any(len(trace) != 9 for trace in group):
        raise ValueError('incomplete probes')
    if any(type(x) not in (int, float) or not -1 <= x <= 1 for t in group for x in t):
        raise ValueError('invalid trace')
    if len({trace[0] for trace in group}) != 1:
        raise ValueError('clone baseline mismatch')
    return [math.fsum(x-t[0] for x in t[1:])/16 for t in group]


def differential(group):
    a, b, _, _ = responses(group)
    return a-b


def specificity(pre, blocks):
    if len(blocks) != 2 or any(len(b) != 3 for b in blocks):
        raise ValueError('incomplete cue blocks')
    before = differential(pre)
    details = []
    for block in blocks:
        d, adjusted = [], []
        for trained, cue_only in block:
            post = differential(trained)
            d.append(post-before)
            adjusted.append(post-differential(cue_only))
        details.extend([d, adjusted])
    return details, all(a > .10 and b < -.10 and abs(z) <= .05 for a,b,z in details)


def evaluate(row):
    access = row['access']
    if len(access) != 2 or any(type(x) is not bool for x in access):
        raise ValueError('invalid access')
    if len(row['traces']) != 7:
        raise ValueError('incomplete timing controls')
    scores = [responses(group) for group in row['traces']]
    cs = [v[0] for v in scores]
    evoked = [v[0]-v[3] for v in scores]
    original = cs[0]-cs[1]
    timing = cs[3]-cs[6]
    late = evoked[0]-evoked[3]
    early = evoked[1]-evoked[6]
    interaction = late-early
    details, specific = specificity(row['pre'],row['blocks'])
    screen = all(access) and interaction >= .10 and late > 0
    return dict(cell=row['cell'], access=access, original=original, timing=timing,
                residual=original-timing, late=late, early=early, matched=interaction,
                differences=details, screen=screen, specific=all(access) and specific,
                joint=screen and specific)


def report(scores, used, cap, sha):
    lines = ['# E04A · Matched P04 engineering replay 002', '',
             'The same 32 networks used to develop the assay were tested on every branch.',
             f'Charged {used:,} of {cap:,} provisional units. Both inputs reach the readout in '
             f'{sum(all(s["access"]) for s in scores)} networks.', '',
             '| Diagnostic | Passed out of 32 |','|---|---:|',
             f'| Original pairing threshold | {sum(s["original"]>=.10 for s in scores)} |']
    for key,title in [('screen','Matched timing'), ('specific','Cue assignment'), ('joint','Both')]:
        lines.append(f'| {title} | {sum(s[key] for s in scores)} |')
    lines += ['', 'Counts describe this engineering grid only. They do not estimate prevalence.',
              '', f'Raw SHA-256 `{sha}`', '',
              'Access bits denote cue and outcome paths, respectively. Residual subtracts the '
              'cue-only timing effect. Matched also removes drift measured on blank clones.', '',
              '| Cell | Access | Original | Timing | Residual | Matched | Specific |',
              '|---:|:---:|---:|---:|---:|---:|:---:|']
    for s in sorted(scores,key=lambda s:s['cell']):
        bits = ''.join(str(int(x)) for x in s['access'])
        numbers = ' | '.join(f'{s[k]:.8g}' for k in ('original','timing','residual','matched'))
        lines.append(f"| {s['cell']} | {bits} | {numbers} | {s['specific']} |")
    return ('\n'.join(lines)+'\n').encode()

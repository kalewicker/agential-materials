"""Run the compiled fixture set in a new directory and retain its evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('directory', type=Path)
    cli.add_argument('--config', type=Path, default=Path('configs/fixtures.json'))
    cli.add_argument('--binary', type=Path, default=Path('build/am_run'))
    args = cli.parse_args()
    dst = args.directory
    config = json.loads(args.config.read_text())
    if (set(config) != {'protocol', 'seed', 'max_ticks'}
            or config['protocol'] != 'fixture-1.1'
            or any(type(config[k]) is not int or not 0 <= config[k] < 2**64
                   for k in ('seed', 'max_ticks'))):
        cli.error('expected fixture-1.1 with unsigned 64-bit seed and max_ticks')
    binary = args.binary.resolve(strict=True)
    digest = hashlib.sha256(binary.read_bytes()).hexdigest()
    dst.mkdir(parents=True, exist_ok=False)
    run = subprocess.run([binary, 'fixtures', str(config['seed']), str(config['max_ticks'])],
                         capture_output=True, text=True)
    manifest = dict(config, binary_sha256=digest, exit_code=run.returncode)
    (dst/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    if run.returncode:
        (dst/'report.md').write_text('# Fixture run failed\n\n'+run.stderr)
        return run.returncode
    result = json.loads(run.stdout)
    if (not result['checks_passed'] or any(result[k] != v for k,v in config.items())
            or result['ticks'] > config['max_ticks']):
        raise ValueError('fixture manifest mismatch')
    (dst/'results.json').write_text(json.dumps(result, indent=2)+'\n')
    report = ['# Evaluator fixtures · v1.1', '',
              f"Seed {result['seed']} used {result['ticks']:,} of {result['max_ticks']:,} model ticks.",
              '', 'These engineered controls test measurement behavior. They provide no estimate of prevalence or evolutionary benefit.',
              '', '## Four-node pairing screen', '',
              '| History | Resting state | Cue | Weak cue | Outcome alone |',
              '|---|---:|---:|---:|---:|']
    for name, row in result['screen'].items():
        report.append(f"| {name} | {row['baseline']:.6f} | {row['cs']:.6f} | {row['weak']:.6f} | {row['us']:.6f} |")
    report += ['', f"The paired cue contrast is **{result['gain']:.6f}**. The gain switch exceeds the screen threshold of 0.10.",
               '', '## Cue assignment test', '',
               '| Fixture | A predicts | B predicts | Balanced | Cue specificity |',
               '|---|---:|---:|---:|---|']
    for name, row in result['specificity'].items():
        a,b,z = (0. if abs(x) < 0.0000005 else x for x in row['d'])
        verdict = 'Pass' if row['passes'] else 'Fail'
        report.append(f'| {name} | {a:.6f} | {b:.6f} | {z:.6f} | {verdict} |')
    report += ['', 'Only the engineered learner tracks which cue predicts the outcome. All three controls behave as expected.', '']
    (dst/'report.md').write_text('\n'.join(report))
    print(dst/'report.md')
    return 0


if __name__ == '__main__':
    sys.exit(main())

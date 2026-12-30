"""Run representative, offline release checks. The original exports remain read-only."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent


def check(root, out):
    tests = 0
    manifests = 0
    companions = {'seven-bin/v2.2': {'Lantern_D64_Deferrals.csv'},
                  'seven-bin/v2.3': {'00_START_Lantern_v2_3.md'}}
    for label, files in json.loads((HERE/'layout.json').read_bytes()).items():
        p = root/label
        if 'SHA256SUMS' in files:
            rows = (p/'SHA256SUMS').read_text().splitlines()
            if sorted(t[66:] for t in rows) != sorted(set(files) - {'SHA256SUMS'} - companions.get(label, set())):
                raise ValueError('inventory mismatch in ' + label)
            for t in rows:
                if sha256((p/t[66:]).read_bytes()).hexdigest() != t[:64]:
                    raise ValueError('digest mismatch in ' + label + '/' + t[66:])
            manifests += 1
    print('Export manifests checked', manifests, flush=True)

    def run(label, program, *args, expected=None, artifact=None):
        nonlocal tests
        p = root/label
        print(label, program, flush=True)
        b = subprocess.check_output([sys.executable, '-IBS', program, *args], cwd=p)
        if artifact:
            b = artifact.read_bytes()
        if expected and b != (p/expected).read_bytes():
            raise ValueError('output mismatch for ' + expected)
        tests += 1

    run('equations/first', 'check_lantern.py', expected='checked.txt')
    for src, target in [('verify', 'results.json'), ('verify_bf16', 'bf16_results.txt'),
                        ('verify_moments', 'moments.json'), ('verify_projection', 'projection.json')]:
        run('seven-bin/v2.0', src+'.py', expected=target)
    for name in ['bound', 'alternation', 'schedule', 'stream']:
        run('seven-bin/v2.1', 'check_'+name+'.py', expected=name+'.json')
    run('seven-bin/v2.2', 'audit.py', 'observations', expected='observations/audit.json')
    run('seven-bin/v2.3', 'score.py', 'independent/verdicts.jsonl', 'results/first/decisions.jsonl',
        out/'static', 'static', expected='results/static/measures.json', artifact=out/'static/measures.json')
    run('seven-bin/v2.4', 'prefixes.py', out/'prefix', expected='prefix.json', artifact=out/'prefix')
    run('seven-bin/v2.5', 'sign.py', out/'sign', expected='sign.json', artifact=out/'sign')
    run('seven-bin/v2.10', 'bounds210.py')
    run('seven-bin/v2.10', 'smallproof/check.py')
    for src, data in [('controls', 'controls'), ('check_storage', 'storage'), ('proof_audit', 'audit')]:
        run('scalar/v2.2', src+'.py', expected=data+'.json')
    run('scalar/v2.3', 'targetcheck.py', expected='targetcheck.json')
    run('scalar/v2.3', 'split_bound.py')
    run('scalar/v2.3', 'normal_bound.py')
    run('scalar/v2.4', 'rows24.py', expected='rows24.json')
    run('scalar/v2.4', 'local_seal_audit.py', expected='local_seal.json')
    run('scalar/v2.6', 'change.py', expected='change.json')
    if '--extended' in sys.argv:
        for v in ['6', '7', '8', '9']:
            run('seven-bin/v2.'+v, 'verify.py')
        run('seven-bin/v2.11', 'replay211.py', out/'replay211', '--quick')
        run('scalar/v2.5', 'ticks/ticks.py', expected='ticks/result.json')
    print('Passed', tests, 'programs')


if __name__ == '__main__':
    if sys.argv[1:] not in ([], ['--extended']):
        raise SystemExit('python3 -IBS smoke.py [--extended]')
    with tempfile.TemporaryDirectory() as temp:
        out = Path(temp).resolve()
        os.environ['TMPDIR'] = str(out)
        subprocess.run([sys.executable, '-IBS', HERE/'restore.py', out/'versions'], check=True)
        check(out/'versions', out)

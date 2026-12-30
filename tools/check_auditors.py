"""Exercise the public replay commands in fresh storage, including error paths."""
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
V12 = ROOT / 'earlier/auditor-1.2'
RC1 = ROOT / 'engines/desktop/evidence-rc1'


def need(condition, message):
    if not condition:
        raise ValueError(message)


def invoke(folder, *args, reject=None):
    result = subprocess.run([sys.executable, '-IBS', 'replay.py', *args],
                            cwd=folder, capture_output=True, text=True)
    if reject is not None:
        need(result.returncode == 2 and reject in result.stderr and not result.stdout,
             f'unexpected response for {args}: {result.stderr}')
        return
    need(result.returncode == 0, result.stderr)
    receipt = json.loads(result.stdout)
    need(receipt['manifest_sha256'] == sha256((ROOT / 'SHA256SUMS').read_bytes()).hexdigest(),
         'wrong checkout receipt')
    need(receipt['real_V72'] == 'HOLD' and receipt['native_run'] is False, 'scope')
    return receipt


def files(folder):
    return {p.relative_to(folder): sha256(p.read_bytes()).hexdigest()
            for p in folder.rglob('*') if p.is_file()}


def check_release(folder, dest):
    report = invoke(folder, '--json', '--out', dest)
    receipt = dest / 'verification.json'
    need(report == json.loads(receipt.read_bytes()), 'printed and saved results differ')
    before = files(dest)
    invoke(folder, '--out', dest, reject='new directory')
    need(files(dest) == before, 'reused destination changed')
    invoke(folder, '--out', folder / 'output', reject='outside the checkout')
    return report


def main():
    with TemporaryDirectory(prefix='check-lantern-') as tmp:
        scratch = Path(tmp)
        v = check_release(V12, scratch / 'v12')
        need(v['controls'] == v['matched'] == 607 and v['reference_cases'] == 4896
             and v['chronology_cases'] == 880 and v['arithmetic_shards'] == 3072, 'v1.2 counts')
        need(v['false_accept_relative_error'] == {'constant_shift':'1/4', 'positive_tail':'1'},
             '132-token counterexamples')
        fresh = files(scratch / 'v12/results')
        published = files(V12 / 'evidence/results')
        need(len(fresh) == v['reports_regenerated'] == 12 and len(published) == v['reports_checked'] == 14
             and fresh.items() <= published.items()
             and {p.name for p in published.keys() - fresh.keys()} == {'arithmetic.json', 'sources.json'},
             'reports differ')
        need(files(scratch / 'v12/examples') == files(V12 / 'examples') and v['examples'] == 6,
             'examples differ')
        print('PASS v1.2 controls, 12 regenerated reports, 6 example trees and both historical failures',
              flush=True)

        r = check_release(RC1, scratch / 'rc1')
        need((r['fixtures'], r['calls'], r['witness_checks']) == (618, 3708, 2748),
             'RC1 coverage')
        need(r['active_coordinate_checks'] == 100 and r['full_vector_checks'] == 2
             and r['nonzero_targets_with_recorded_zero'] == 864
             and r['prior_v12_comparisons'] == dict(settings=42, prior_vector_pairs=33, maxima_coordinates=64),
             'RC1 observation coverage')
        counts = r['all']
        need([counts[k] for k in ('accurate','wrong','refused','false_proxy','accurate_false_proxy')]
             == [1584, 1116, 1008, 1152, 36], 'RC1 outcomes')
        for i, accuracy, proxy in ((28,'PASS','FAIL'), (77,'NA','NA'), (90,'FAIL','FAIL')):
            report = invoke(RC1, '--row', str(i), 'FP64', 'on')
            row = report['row']
            need((row['index'], row['mode'], row['fallback'], row['accuracy'], row['proxy'])
                 == (i, 'FP64', 1, accuracy, proxy), f'row {i}')
            if i == 77:
                need('z_axis' not in row and row['route'] == 'refused', 'invented refusal output')
            else:
                need(report['checks']['full_vector'], 'missing vector check')
            if i == 28:
                example = report['fixture28']
                need(example == r['fixture28'] and Fraction(example['target']) == 1
                     and 10*abs(Fraction(example['delivered']) - 1) <= 1
                     and abs(Fraction(example['proxy']) - 1) > Fraction(example['radius']),
                     'fixture 28 must be accurate with a false bound')
        last = invoke(RC1, '--row', '617', 'BF16', 'off')
        need(last['row']['index'] == 617 and last['row']['fallback'] == 0
             and last['row']['mode'] == 'BF16' and not last['checks']['full_vector'],
             'last request or missing-vector scope')
        invoke(RC1, '--row', '618', 'FP64', 'on', reject='INDEX')
        invoke(RC1, '--row', '0', 'FP16', 'on', reject='FP32')
        invoke(RC1, '--row', '0', 'BF16', 'yes', reject='on or off')
        print('PASS RC1 request grid, rows 28/77/90/617, invalid arguments and output protection')


if __name__ == '__main__':
    main()

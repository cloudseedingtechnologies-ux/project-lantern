"""Replay v1.2 from the public checkout. No nested archives or native builds.

The control suite receives reconstructed synthetic returns and pinned v1.1
controls. Study counters are checked against saved shards and the independent
CSV. The long-study timings and the original archive provenance remain records.
"""
import csv
import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

import archived32
import audit
import extended
import lantern12
import qualification
import sources
from audit import need
from study.census.compare import compare


def _read(file):
    return json.loads(file.read_bytes())


def _receipts(root, results):
    """Match the entire public results directory to both historical runs."""
    actual = sources.files(results)
    need(len(actual) == 14, 'v1.2 report count')
    for version in ('312', '313'):
        path = root.parent / '132-token/results/replay' / f'receiver{version}.json'
        receipt = _read(path)
        need(actual == receipt['results'], f'v1.2 report digests / {version}')
        need(receipt['controls'] == receipt['matched'] == 607, 'v1.2 receipt totals')
    return actual


def _prior_controls(root, results):
    """Verify the public v1.1 reports and the shared control source."""
    prior = root.parent / 'auditor-1.1'
    receipt = root / 'inputs' / sources.RECEIPT
    # The public receipt has a documented privacy edit. Match both sides of
    # that mapping without requiring any original private bytes.
    repo = root.parents[1]
    with (repo / 'docs/public-edits.csv').open(encoding='utf8', newline='') as f:
        edits = [row for row in csv.DictReader(f) if row['path'] == receipt.relative_to(repo).as_posix()]
    need(len(edits) == 1 and edits[0]['assembly_sha256'] == sources.EXTRA[sources.RECEIPT]
         and edits[0]['public_sha256'] == sources.sha_file(receipt), 'public v1.1 receipt')
    pins = _read(receipt)
    provenance = _read(results / 'sources.json')
    data = prior / 'evidence/results'
    need(sources.files(data) == pins['result_hashes'] == provenance['historical_result_hashes'],
         'v1.1 report digests')
    need(pins['summary'] == _read(data / 'summary.json') == provenance['historical_summary'],
         'v1.1 totals')
    for old, new in [('src/controls.py', 'tests/baseline_controls.py'),
                     ('src/toy.py', 'src/toy.py'), ('src/lineage.py', 'src/lineage.py')]:
        need((prior / old).read_bytes() == (root / new).read_bytes(), 'v1.1 source / ' + old)
    return _read(data / 'controls.json')['integrated']


def _synthetic_returns(root):
    """Regenerate the scheduled 60 × 64 binary32 words from the public recipe."""
    data = bytearray()
    for i in range(60):
        _, _, scores, values = archived32.generate(i)
        base = archived32.run(*archived32.leaves(scores, values))
        data.extend(archived32.encode(archived32.shifted(base) if i % 7 == 0 else base))
    raw = bytes(data)
    digest = _read(root / 'evidence/astra-heads-local.json')['returns_sha256']
    need(len(raw) == 15360 and audit.sha(raw) == digest, 'synthetic binary32 reconstruction')
    return raw


def _study(root, results):
    """Recompute aggregates without claiming to reproduce old jobs or timings."""
    study = root / 'study'
    shards = study / 'arithmetic'
    summary = extended.summary(shards)
    need(summary == _read(study / 'summary.json') and summary['complete']
         and summary['shards'] == 3072 and not summary['first_diagnostic_disagreements'],
         'arithmetic shard summary')
    counts = compare(study / 'census/counts.csv', shards)
    need(counts == _read(study / 'census/comparison.json')
         and counts['shard_root'] == summary['shard_root']
         and all(summary['counts'][k] == v for k, v in counts['counts'].items()),
         'independent arithmetic census')
    saved = _read(results / 'arithmetic.json')
    for key in ('experiment', 'shard_root', 'shards', 'attempted', 'counts', 'by_family'):
        need(saved[key] == summary[key], 'arithmetic report / ' + key)
    need(saved['cpp_count_checks'] == counts['fields_per_shard'] * counts['shards_matched']
         and saved['cpp_csv'] == counts['csv_sha256'], 'census digest or field count')
    return saved


def run(root, output=None):
    """Execute the shared qualification in scratch and return only a public summary."""
    root = Path(root).resolve()
    if output is not None:
        output = Path(output)
        need(not output.is_symlink() and not output.exists()
             and not output.resolve().is_relative_to(root.parents[1]),
             'choose a new output directory outside the checkout')
    results = root / 'evidence/results'
    expected = _receipts(root, results)
    frozen = _prior_controls(root, results)
    raw = _synthetic_returns(root)
    study = _study(root, results)

    with TemporaryDirectory(prefix='lantern12-') as tmp:
        work = Path(tmp).resolve()
        need(not work.is_relative_to(root.parents[1]), 'choose scratch outside the checkout')
        fresh = qualification.run_controls(root, work, raw, study, frozen)
        generated = sources.files(fresh)
        need(set(expected) - set(generated) == {'sources.json', 'arithmetic.json'},
             'unexpected v1.2 report inventory')
        for name, digest in generated.items():
            need(expected[name] == digest, 'different public replay result / ' + name)
        need(sources.files(work / 'examples') == sources.files(root / 'examples'),
             'different public v1.2 examples')
        summary = _read(fresh / 'summary.json')
        need(summary['named_controls'] == summary['matched'] == 607
             and summary['all_expected'], 'v1.2 control mismatch')
        original = _read(fresh / 'defaults.json')['original']
        failures = {row['case']: row['relative_error'] for row in original['rows']
                    if row['default_call'] and row['case'] in ('constant_shift', 'positive_tail')
                    and row['result'] == 'FALSE ACCEPT' and row['pre_check'] == 'FAIL'}
        need(failures == {'constant_shift': '1/4', 'positive_tail': '1'},
             '132-token counterexamples changed')

        if output is not None:
            output.mkdir(mode=0o700)
            shutil.copytree(fresh, output / 'results')
            shutil.copytree(work / 'examples', output / 'examples')

    return dict(release=summary['release'], scope='public checkout',
                controls=summary['named_controls'], matched=summary['matched'],
                reference_cases=summary['reference_grid']['matched'],
                chronology_cases=summary['chronology_grid']['matched'],
                examples=len(lantern12.SCENARIOS), reports_checked=len(expected),
                reports_regenerated=len(generated), regenerated_sha256=generated,
                archived_reports=['sources.json', 'arithmetic.json'],
                synthetic_binary32_bytes=len(raw), arithmetic_shards=study['shards'],
                arithmetic_scope='saved aggregates checked against the archived census',
                false_accept_relative_error=failures, native_run=False,
                real_V72=summary['real_V72'])

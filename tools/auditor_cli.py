"""Command-line support for the two public Lantern Evidence Auditor replays."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from verify import verify

REPO = Path(__file__).resolve().parents[1]


def parse_row(args, parser):
    index, mode, fallback = args
    if not index.isascii() or not index.isdecimal() or len(index) > 3 or int(index) >= 618:
        parser.error('INDEX must be an integer from 0 through 617')
    if mode not in ('FP64', 'FP32', 'BF16') or fallback not in ('on', 'off'):
        parser.error('use FP64, FP32 or BF16 followed by on or off')
    return int(index), mode, fallback


def main(root, *, rc1=False):
    release = '1.3.0-rc1' if rc1 else '1.2.0'
    parser = argparse.ArgumentParser(
        description=f'Check the public Lantern {release} evidence offline.', allow_abbrev=False)
    parser.add_argument('--json', action='store_true', help='print the full verification receipt')
    parser.add_argument('--out', type=Path, help='write verification.json in a new directory outside the checkout')
    if rc1:
        parser.add_argument('--row', nargs=3, metavar=('INDEX', 'FORMAT', 'FALLBACK'),
                            help='report one public record as JSON, e.g. 28 FP64 on')
    else:
        parser.add_argument('--upstream', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if getattr(args, 'upstream', False):
        parser.error('the original upstream archives are private. Use replay.py for public checks.')
    row = parse_row(args.row, parser) if rc1 and args.row else None
    if not __debug__:
        parser.error('run without -O or -OO')
    if args.out is not None:
        if args.out.is_symlink() or args.out.exists() or args.out.resolve().is_relative_to(REPO):
            parser.error('--out must name a new directory outside the checkout')
        if not args.out.parent.is_dir():
            parser.error('the parent of --out must exist')

    try:
        # Verify sibling ledgers and code as well as the release-local inventory.
        # Never fall back to a weaker check when an input or manifest is missing.
        verify(REPO, strict=True)
        verify(root, strict=True)
        sys.path.insert(0, str(root))
        if not rc1:
            sys.path[1:1] = [str(root / sub) for sub in ('src', 'tests', 'native')]
        import public_replay
        result = public_replay.run(root, row=row) if rc1 else public_replay.run(root, output=args.out)
        if result['release'] != release or result['native_run'] is not False or result['real_V72'] != 'HOLD':
            raise ValueError('unexpected replay scope')
        result['manifest_sha256'] = hashlib.sha256((REPO / 'SHA256SUMS').read_bytes()).hexdigest()
        payload = json.dumps(result, indent=2, allow_nan=False, sort_keys=True) + '\n'
        if args.out is not None:
            if rc1:
                args.out.mkdir(mode=0o700)
            with (args.out / 'verification.json').open('x', encoding='utf8') as stream:
                stream.write(payload)
    except (ValueError, OSError, KeyError, AssertionError, ArithmeticError, ImportError) as exc:
        parser.exit(1, f'Lantern {release} verification failed: {exc}\n')

    if args.json or row is not None:
        sys.stdout.write(payload)
    else:
        print(f'PASS Lantern {release} public replay')
        if rc1:
            print(f"{result['fixtures']:,} regenerated fixtures, {result['calls']:,} recorded requests")
            print(f"{result['witness_checks']:,} witnesses, {result['active_coordinate_checks']} output "
                  f"coordinates, {result['full_vector_checks']} full delivered vectors checked")
            counts = result['all']
            print(f"{counts['accurate']:,} accurate, {counts['wrong']:,} wrong, "
                  f"{counts['refused']:,} refused, {counts['false_proxy']:,} false proxy bounds")
        else:
            print(f"{result['matched']}/{result['controls']} controls, "
                  f"{result['reference_cases']:,} reference cases, "
                  f"{result['chronology_cases']:,} chronology checks")
            print(f"{result['reports_regenerated']} reports regenerated, "
                  f"{len(result['archived_reports'])} historical reports checked")
        print('Public evidence only. No native router run. Real V72 HOLD.')

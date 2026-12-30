"""Reconstruct the exported research layouts in an absent directory."""
import argparse
import csv
from hashlib import sha256
import json
import lzma
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
PIN = re.compile(rb'([a-f0-9]{64})  ([^\r\n]+)\r?\n?')


def inside(root, name):
    p = (root / name).resolve()
    if not p.is_relative_to(root) or Path(name).is_absolute() or '..' in Path(name).parts:
        raise ValueError(name)
    return p


def digest(data):
    return sha256(data).hexdigest()


def adapt(root, table, changes):
    """Update plain checksum lists in scratch only. Preserve historical exceptions."""
    lists = [inside(root, key) for key in table if (Path(key).name.isupper() or Path(key).name == 'POLICY_initial')
             and key != 'old/SHA256SUMS' and table[key][-1] < 1_000_000]
    rewrites = set()
    for _ in range(len(lists) + 1):
        changed = False
        for file in lists:
            before = file.read_bytes()
            rows = before.splitlines(keepends=True)
            if not rows or not all(PIN.fullmatch(row) for row in rows):
                continue
            after = bytearray()
            for row in rows:
                h, name = PIN.fullmatch(row).groups()
                item = (file.parent / name.decode()).resolve()
                if not item.is_relative_to(root):
                    raise ValueError(name)
                if file.name == 'SHA256SUMS' and not item.is_file():
                    continue
                after.extend(changes.get(h.decode(), h.decode()).encode() + row[64:])
            if after != before:
                changes[digest(before)] = digest(after)
                file.write_bytes(after)
                rewrites.add(file)
                changed = True
        if not changed:
            return len(rewrites)
    raise RuntimeError('Cyclic checksum dependency')


def restore(destination, selected=(), historical=False):
    layout = json.loads((ROOT / 'layout.json').read_bytes())
    names = list(selected or layout.keys())
    if len(names) != len(set(names)) or set(names) - layout.keys():
        raise ValueError('Choose distinct entries from ' + ', '.join(layout))
    with (ROOT / 'edited.csv').open(encoding='utf8') as f:
        edits = list(csv.DictReader(f))
    destination = Path(destination).resolve()
    destination.mkdir(mode=0o700)
    for release in names:
        out = inside(destination, release)
        table = layout[release]
        for key, (source, mode, h, n) in table.items():
            data = inside(ROOT, source).read_bytes()
            if mode == 'xz':
                data = lzma.decompress(data)
            elif mode != 'raw':
                raise ValueError(mode)
            if len(data) != n or digest(data) != h:
                raise ValueError(f'Bad export data for {release}/{key}')
            p = inside(out, key)
            p.parent.mkdir(parents=True, exist_ok=True)
            with p.open('xb') as f:
                f.write(data)
        changes = {row['original_sha256']: table[row['name']][2]
                   for row in edits if row['release'] == release}
        count = 0 if historical else adapt(out, table, changes)
        print(f'{release}  {len(table)} files checked, {count} export checksum lists adjusted')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination')
    parser.add_argument('releases', nargs='*')
    parser.add_argument('--historical', action='store_true',
                        help='keep old checksum lists verbatim, including out-of-scope files')
    args = parser.parse_args()
    restore(args.destination, args.releases, args.historical)

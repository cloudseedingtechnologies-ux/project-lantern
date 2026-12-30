"""Verify the byte inventory at the repository root, without following symlinks."""
from pathlib import Path
import hashlib
import re
import sys

def verify(root, *, strict=False):
    manifest = root/'SHA256SUMS'
    if manifest.is_symlink() or not manifest.is_file():
        raise ValueError(f'missing or unsafe manifest: {manifest}')
    seen = set()
    for n,line in enumerate(manifest.read_text('utf8').splitlines(), 1):
        m = re.fullmatch(r'([a-f0-9]{64})  (.+)',line)
        if not m:
            raise ValueError(f'invalid manifest line {n}')
        digest, name = m.groups()
        p = root/name
        if (Path(name).is_absolute() or set(Path(name).parts) & {'..','.git'} or
            name in seen or name == 'SHA256SUMS' or Path(name).as_posix()!=name or
            p.is_symlink()
            or p.resolve()!=p or not p.is_file()):
            raise ValueError(f'unsafe, repeated or missing file: {name}')
        if hashlib.sha256(p.read_bytes()).hexdigest() != digest:
            raise ValueError(f'digest mismatch: {name}')
        seen.add(name)
    if not seen:
        raise ValueError('empty manifest')
    if strict:
        found = {p.relative_to(root).as_posix() for p in root.rglob('*')
                 if '.git' not in p.relative_to(root).parts and (p.is_symlink() or p.is_file()) and p != manifest}
        if seen != found:
            raise ValueError(f'file list differs: {sorted(found^seen)[:10]}')
    return len(seen)


def check():
    strict = '--strict' in sys.argv
    count = verify(Path(__file__).resolve().parents[1], strict=strict)
    print(f'PASS {count:,} snapshot digests checked')
    if strict:
        print('PASS exact file inventory')

if __name__ == '__main__':
    check()

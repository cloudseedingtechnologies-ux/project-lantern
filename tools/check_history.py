"""Check the recovered files and run the two independent saved-result replays."""
from pathlib import Path
import csv
import gzip
import hashlib
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    with (ROOT/'docs/recovered-files.csv').open(encoding='utf-8', newline='') as fp:
        rows = list(csv.DictReader(fp))
    if not rows or len(rows) != len({r['path'] for r in rows}):
        raise ValueError('Empty or duplicate inventory')
    with tempfile.TemporaryDirectory(prefix='lantern-replay-') as tmp:
        stage = Path(tmp)/'132-token'
        shutil.copytree(ROOT/'earlier/132-token', stage)
        for record in rows:
            path = (ROOT / record['path']).resolve()
            if not path.is_relative_to(ROOT):
                raise ValueError('Path outside this checkout')
            data = path.read_bytes()
            if hashlib.sha256(data).hexdigest() != record['export_sha256']:
                raise ValueError(record['path'])
            if record['path'] == 'earlier/132-token/results/mix/wire.bin.gz':
                binary = gzip.decompress(data)
                if hashlib.sha256(binary).hexdigest() != record['original_sha256']:
                    raise ValueError('Synthetic test input does not match the source')
                (stage/'results/mix/wire.bin').write_bytes(binary)
        print(f'PASS  {len(rows)} recovered files and the original synthetic input digest.', flush=True)
        for directory, script in ((stage,'verify_results.py'), (ROOT/'earlier/45-refusals','verify.py')):
            subprocess.run([sys.executable, '-IBS', script], cwd=directory, check=True)


if __name__ == '__main__':
    main()

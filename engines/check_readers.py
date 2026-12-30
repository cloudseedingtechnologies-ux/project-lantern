"""Compare the five offline reader demos against their preserved outputs."""
from pathlib import Path
import hashlib
import subprocess
import sys

READERS = {
    'factor': [('expected.json', 'demo.py', '--self-test'), ('examples.json', 'examples.py')],
    'strand': [('expected.json', 'demo.py', '--self-test')],
    'duet': [('expected.json', 'smoke.py'), ('binding.json', 'delivery8/binding.py')],
    'orbit': [('expected.json', 'smoke.py')],
    'horizon': [('expected.json', 'smoke.py')],
}


def main():
    for reader, tests in READERS.items():
        folder = Path(__file__).resolve().parent / 'desktop' / reader / 'portable'
        if reader != 'factor':
            for line in (folder / 'SHA256SUMS').read_text().splitlines():
                digest, filename = line.split(maxsplit=1)
                src = (folder / filename).resolve()
                if not src.is_relative_to(folder) or hashlib.sha256(src.read_bytes()).hexdigest() != digest:
                    raise SystemExit(f'{reader} manifest mismatch at {filename}')
        for expected, *cmd in tests:
            output = subprocess.check_output([sys.executable, '-IBS', *cmd], cwd=folder)
            if output != (folder / expected).read_bytes():
                raise SystemExit(f'{reader} output mismatch for {expected}')
            print(reader, expected, 'OK', flush=True)


if __name__ == '__main__':
    main()

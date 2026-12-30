"""Read pinned passive Desktop references without extraction or execution."""
from zipfile import ZipFile
from pathlib import Path
from hashlib import sha256
import sys
import json

PINS = {
    'Seven-Bins': 'bd4ae4e14d2de4416adb3175d3962d29f52c0fbd3a4c82b1bfec2ff656d34d08',
    'Sign-Comparison': 'bc72f74f802aef89e18c80500a39323a51650389df558a32b7ca24494f2f6459',
}
REFS = {
    'Seven-Bins': ['STATEMENT.md', 'engineering/CENTER.md', 'review/centered/README.md',
                   'review/ceiling/README.md', 'review/short_proof/README.md', 'SUPPLEMENT.md',
                   'review/proof/README.md', 'review/limbs/README.md', 'review/wide/README.md',
                   'review/series/README.md', 'post/README.md', 'review/centered/receipt.json',
                   'review/series/receipt.json', 'review/wide/receipt.json'],
    'Sign-Comparison': ['MATH.md', 'rank/README.md', 'rank-audit/README.md', 'rank/range.json'],
}

def read(location):
    result = {}
    for kit,digest in PINS.items():
        base = 'Lantern-Desktop-' + kit + '-v1.0.0'
        path = location / (base + '.zip')
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError('zip digest ' + base)
        with ZipFile(path) as z:
            manifest = z.read(base + '/SHA256SUMS').decode()
            manifest = {item.lstrip('*./'): h for h, item in (line.split(None, 1) for line in manifest.splitlines() if line)}
            for name in REFS[kit]:
                data = z.read(base + '/' + name)
                if manifest[name] != sha256(data).hexdigest():
                    raise ValueError('manifest digest ' + name)
                result[kit + '/' + name] = data
    return result

if __name__ == '__main__':
    data = read(Path(sys.argv[1]))
    if len(sys.argv) > 2:
        for name in sys.argv[2:]:
            print(name)
            print(data[name].decode())
    else:
        print(json.dumps({'pins':PINS, 'references':{name:sha256(data[name]).hexdigest() for name in data}}, indent=2))

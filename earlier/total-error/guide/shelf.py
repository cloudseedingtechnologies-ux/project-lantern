import csv, hashlib, json, re
from collections import Counter
from pathlib import Path
from urllib.parse import unquote
def rows(name):
    with open(name, newline='', encoding='utf-8') as f:
        yield from csv.DictReader(f)
atlas = Path('atlas.html').read_text(encoding='utf-8')
families = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', atlas, re.S)[1])
dirs = {(f['id'], d) for f in families for d in f['support']}
shelf = list(rows('verification-shelf.csv'))
assert dirs == {(r['family'], r['verification_directory']) for r in shelf}
assert len(dirs) == len(shelf) == 33
pin = '0364b3e06d1c3b91010358658966a9ae79491f15'
expected = {unquote(r['verification_directory'].split(pin+'/')[1]) + '/': int(r['assets']) for r in shelf}
prefix = next(p for p in expected if '/The-maximum-number-of-mutually-unbiased-' in p)
folder = prefix + 'saved-run/execution/data/'
files, counts = {}, Counter()
for row in rows('files.csv'):
    path = row['path']
    if path.startswith(folder):
        files[path[len(folder):]] = (int(row['bytes']), row['sha256'])
    if '/verification/' in path:
        counts[path.split('/verification/')[0] + '/verification/'] += 1
assert all(counts[p] == n for p, n in expected.items())
empty = (8, hashlib.sha256(bytes(8)).hexdigest())
bad = [files[f'batches/bad{i}.bin'] for i in range(88)]
assert all(f'batches/f{i}.bin' in files for i in range(88))
assert bad.count(empty) == 73
assert all(files[k] == empty for k in ['fb1bad.bin'] + [f'fb1cbad{i}.bin' for i in range(4)])
totals = {0}
for size, _ in bad:
    candidates = {n for n in range(257) if 0 <= size-8-356*n <= 2880*n and (size-8-356*n) % 288 == 0}
    totals = {a + b for a in totals for b in candidates}
print(len(dirs), len({f for f,d in dirs}), sum(expected.values()), sorted(totals))

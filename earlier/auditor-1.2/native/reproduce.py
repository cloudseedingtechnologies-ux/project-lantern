"""Optional native capture. Requires private input B plus g++ with C++23 support."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
PIN = '60be159d02dfb88452a66d75168122f9ac0f08f03270da12f44c38f38b47f5fd'
BASE = 'Lantern_W142_Carbon_V72_Research_Package/'
OPTS = ('-O0', '-O3')
VARIANTS = ('original', 'isolated_change')
OLD = '''    rem <<= 1U;
    if (rem >= den_q112) {
      rem -= den_q112;
      quo |= (U128(1ULL) << static_cast<unsigned>(b));
    }'''
NEW = '''    if (rem >= den_q112 - rem) {
      rem -= den_q112 - rem;
      quo |= (U128(1ULL) << static_cast<unsigned>(b));
    } else { rem += rem; }'''


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(value, what):
    if not value:
        raise ValueError(what)


def vetted(path):
    require(path.stat().st_size == 139169, 'source size')
    archive = path.read_bytes()
    require(digest(archive) == PIN, 'source SHA-256')
    with ZipFile(io.BytesIO(archive)) as z:
        manifest = z.read(BASE + 'SHA256SUMS').decode('ascii').splitlines()
        files = {}
        for line in manifest:
            pin, name = line.split('  ')
            require(name == Path(name).name and name not in files, 'source name')
            files[name] = z.read(BASE + name)
            require(digest(files[name]) == pin, 'member SHA-256')
        require(len(files) == 10 and sorted(z.namelist()) ==
                sorted(BASE + p for p in [*files, 'SHA256SUMS']), 'inventory')
    headers = {k: data for k, data in files.items() if k.endswith('.hpp')}
    require(sorted(k[:3] for k in headers) == ['397', '402', '407'], 'headers')
    return headers


def capture(path, out, expected, gap=False):
    headers = vetted(path)
    src = 'gap.cpp' if gap else 'capture.cpp'
    run = ['./capture'] + (['sweep'] if gap else [])
    driver = (HERE / src).read_bytes()
    out.mkdir(parents=False, exist_ok=False)
    log = {'archive': PIN, 'driver': digest(driver), 'run': run, 'headers': {k: digest(v) for k, v in headers.items()},
           'commands': [], 'python': platform.python_version(), 'arch': platform.machine(),
           'compiler': subprocess.check_output(['g++', '--version'], text=True).splitlines()[0],
           'transcripts': {}}
    with tempfile.TemporaryDirectory(prefix='lantern-capture-') as tmp:
        p = Path(tmp)
        for name, binary in headers.items():
            (p / name).write_bytes(binary)
        (p / src).write_bytes(driver)
        h = next(p.glob('407_*.hpp'))
        for variant in VARIANTS:
            if variant == 'isolated_change':
                code = h.read_text()
                require(code.count(OLD) == 1, 'expected a single original divider')
                h.write_text(code.replace(OLD, NEW))
                log['experimental_407'] = digest(h.read_bytes())
            for opt in OPTS:
                cmd = ['g++', '-std=c++23', opt, '-ffp-contract=off', '-fno-fast-math',
                       src, '-o', 'capture']
                log['commands'].append([variant, cmd])
                subprocess.run(cmd, cwd=p, check=True, timeout=180)
                name = variant + opt + '.txt'
                with (out / name).open('xb') as dest:
                    subprocess.run(run, cwd=p, stdout=dest, check=True, timeout=360)
                log['transcripts'][name] = digest((out / name).read_bytes())
    log['optimization_agrees'] = all(
        (out / (v + '-O0.txt')).read_bytes() == (out / (v + '-O3.txt')).read_bytes()
        for v in VARIANTS)
    ok = log['optimization_agrees']
    if expected is not None:
        log['matches_capture'] = {k: (expected / k).read_bytes() == (out / k).read_bytes()
                                  for k in log['transcripts']}
        ok = ok and all(log['matches_capture'].values())
    (out / 'native.json').write_text(json.dumps(log, indent=2, sort_keys=True) + '\n')
    print(json.dumps(log, indent=2, sort_keys=True))
    require(ok, 'native disagreement, retain transcripts for review')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('bundle', type=Path)
    ap.add_argument('--out', type=Path, required=True, help='new output directory')
    ap.add_argument('--compare', type=Path, help='directory with expected transcripts')
    ap.add_argument('--gap', action='store_true', help='run small two-token boundary study instead')
    args = ap.parse_args()
    capture(args.bundle, args.out, args.compare, args.gap)


"""Offline deterministic replay for the text-only Mosaic export."""
import argparse
import csv
import gzip
import io
import runpy
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent
A = ROOT / "adaptive"
B = A / "base"
C = ROOT / "compass"
sys.path.insert(0, str(A))
import run as R
import edge_run


def insist(ok, detail):
    if not ok:
        raise ValueError(detail)


def seed(name):
    return name.read_text().strip()


def records(path):
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


# Removing one archived binary fixture changes the Split manifest and
# downstream source modules embedding its digest. Old digest -> text export.
EXPORT_PINS = {
    "5d56ca5e254500c87587bad5471a2f8fe977d93c6f85230f683073a034b63e94": "159f214f4b8ca3c700e7ef23382dff3198541d6b30744da4d604280e118b04ca",
    "798263fd43b72bf6384541bedacb5790264502eabcf826003634806898132167": "c85329b7f91900125a39d26ad260015b578b6134b943491fd9986490bb549277",
    "7e5a413408761a114795d11ec549f9ff032fd2c3c76e82fee5bbd1203b2b7bbb": "a4aec247136a1aa443d9b2ba73c95d99457fa163e10db9eeb7abf3a9e45c90b5",
    "b968f9c2b79de9469cdc138d9383ba11d4e1a52559fe4cd248919c6bbcc554f3": "59efb6fec356f7f0edfa3bbf4635fe05ecaf9225286b81350f3585e12a07a651",
    "fc1ab4e305a04c6eeca1d6fabd54193d6a4022a994579c09321b2b437b4bd236": "a5eaeca5eb7eff9eb239c7cf8e96a242032fca8ac2c396c1dc4e9cb943caec5e"
}


def pins():
    """Verify the original protocol entries for files in this export."""
    for path in (A / 'extra.sha256', A / 'protocol.sha256', B / 'lock.sha256'):
        for line in path.read_text().splitlines():
            want, name = line.split('  ', 1)
            f = path.parent / name
            if not f.exists() and (f.name == 'SHA256SUMS' or f.suffix in ('.xz', '.gz', '.bin')):
                continue
            if want in EXPORT_PINS:
                want = EXPORT_PINS[want]
            insist(R.h(f.read_bytes()) == want, f)
    for name in ('compass.py', 'fold.py'):
        insist((C / name).read_bytes() == (B / name).read_bytes(), name)


def check_compass(full):
    cases = runpy.run_path(str(B / "original/gen.py"))["cases"]
    ledger = records(C / "seeded/requests.csv")
    count = 0
    for sid, family, wire, qs in cases(bytes.fromhex(seed(C / "seed.txt"))):
        state, meta = R.M.C.prepare(wire)
        for i, (a, b) in enumerate(qs, start=1):
            r = R.M.C.query(state, a, b)
            row = ledger[count]
            expect = dict(id=sid, family=family, wire=R.h(wire), index=i, a=a, b=b)
            expect.update({"Compass_" + k: r[k] for k in R.keys})
            for k, v in expect.items():
                insist(str(v) == row[k], (sid, i, k, v, row[k]))
            count += 1
        if not full:
            break
    insist(count == (384 if full else 16), count)
    print("Compass", count, "queries matched", flush=True)


def check_base(tmp, full):
    for panel in (('zero', 'stress', 'wide', 'primary') if full else ('zero',)):
        out = tmp / panel
        want = B / 'evidence' / panel
        with redirect_stdout(io.StringIO()):
            R.panel.run(panel, seed(B / "seed.txt"), out)
        for name in ('decisions.csv', 'preparation.csv'):
            insist((out / name).read_bytes() == (want / name).read_bytes(), (panel, name))
        data = gzip.decompress((out / 'proofs.jsonl.gz').read_bytes())
        insist(data == (want / 'proofs.jsonl').read_bytes(), (panel, "proofs"))
        print("Mosaic 1.0", panel, len(records(out / "decisions.csv")), "queries matched", flush=True)


def check_adaptive(tmp, full):
    for name, generator, ds, lock in (
            ('new', R.I.cases, 'seed.txt', 'protocol.sha256'),
            ('edge', edge_run.extra, 'extra-seed.txt', 'extra.sha256')):
        key = R.h((A / lock).read_bytes())
        evidence = A / 'evidence' / name
        results, info = [], []
        for index, case in enumerate(generator(seed(A / ds))):
            meta, calls, times, caps = R.trial((index, key, case))
            results.extend(calls)
            info.append(meta)
            if not full:
                break
        rows, proofs, ledger = (list(c) for c in zip(*results))
        insist(len(rows) == (1152 if full else 16), name)
        for table, values in (('preparation.csv', info), ('decisions.csv', rows)):
            out = tmp / (name + table)
            R.panel.table(out, values)
            data = (evidence / table).read_bytes()
            insist(data == out.read_bytes() if full else data.startswith(out.read_bytes()), (name, table))
        actual = b'\n'.join(proofs) + b'\n'
        data = (evidence / 'proofs.jsonl').read_bytes()
        insist(data == actual if full else data.startswith(actual), (name, "proofs"))
        payload = R.codec.encode(ledger)
        insist(R.codec.decode(payload, R.codec.commit(ledger)) == ledger, name)
        print("Mosaic 1.1", name, len(rows), "queries matched", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full', action='store_true', help="all six generated Mosaic panels and the Compass seeded panel")
    full = parser.parse_args().full
    pins()
    R.cfg()
    R.M.F.audit_bank()
    R.codec.controls()
    R.J.R.controls()
    check_compass(full)
    with tempfile.TemporaryDirectory() as dst:
        check_base(Path(dst), full)
        check_adaptive(Path(dst), full)

"""Resolve and verify the host reader checkout before importing it."""
from pathlib import Path
import hashlib
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "horizon13/turbo.py").is_file())


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sources():
    seen = set()
    for row in (HERE / 'INPUTS.sha256').read_text().splitlines():
        value, name = row.split('  ', 1)
        path = ROOT / name
        need(name not in seen and path.resolve().is_relative_to(ROOT) and not path.is_symlink()
             and digest(path) == value, ('source', name))
        seen.add(name)
    need('horizon13/turbo.py' in seen, 'missing turbo')
    sys.path[:0] = [str(HERE), str(ROOT / 'delivery10')]
    return digest(HERE / 'INPUTS.sha256')


def inputs(panel):
    pins = json.loads((HERE / 'panels.json').read_bytes())
    need(panel in pins, ('panel', panel))
    paths = [ROOT / 'work' / (prefix + panel) for prefix in ('f', 'z', 'q', 'rv')]
    for path, pin in zip(paths, pins[panel], strict=True):
        receipt = path / 'receipt.json'
        need(digest(receipt) == pin, ('receipt', path.name))
        files = {p.name: digest(p) for p in path.iterdir() if p.name != 'receipt.json'}
        need(files == json.loads(receipt.read_bytes())['files'], ('files', path.name))
    return paths


def rows(path):
    return [json.loads(s) for s in (path/'streams.jsonl').read_text().splitlines()]

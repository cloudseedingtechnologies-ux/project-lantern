#!/usr/bin/env python3
"""Cross-check the saved results with the pinned independent oracle's dense math."""
from pathlib import Path
import json
import runpy
import sys
import types

HERE = Path(__file__).resolve().parent
p = runpy.run_path(str(HERE/'prefixcheck.py'))
root = Path(sys.argv[1])
need = p['require']
oracle = types.ModuleType('reference')
code = p['pinned'](p['ORACLE'], (root / p['ORACLE']).read_bytes())
exec(compile(code, p['ORACLE'], 'exec'), oracle.__dict__)
blocks, _, archives, desktop = p['inputs'](root)
out = json.loads((HERE/'results.json').read_bytes())
vectors = (HERE/'nearest50.jsonl').read_text(encoding='ascii')
need(vectors == ''.join(p['vectors'](out)), 'nearest-vector file')
records = {tuple(r['key']): r for r in out['cases']}
need(len(records) == len(out['cases']) == 50, 'coverage')
count = 0
for bid, rows, queries in blocks:
    if not any(k[:3] == bid for k in archives):
        continue
    block = oracle.densify(rows, bid[0])
    for q in queries:
        key = bid + q[:3]
        if key not in archives:
            continue
        r = records.pop(key)
        line, prefix = archives[key]
        need((line, prefix) == (r['line'], r['observed_prefix_hex']), 'case identity')
        _, _, g, u, axis = q
        query = oracle.rotate(tuple(4*x for x in u) + tuple(g*x for x in axis))
        data = []
        for wire, _, _, v, mass in block:
            tick, rem = divmod(oracle.dot(wire, query), 64)
            need(rem == 0, 'Walsh normalization')
            data.append((tick, v, mass))
        box = oracle.summed(data)
        d, spread, nums, width = box
        for j, x in enumerate(nums):
            lo, hi = x-width, x+width
            lb = oracle.bf16(lo, 16*(d+spread if lo >= 0 else d))
            ub = oracle.bf16(hi, 16*(d if hi >= 0 else d+spread))
            need(lb == ub == r['nearest_64'][4*j:4*j+4], 'nearest vector')
            count += 1
        cases = {
            'desktop_ppq': desktop[key],
            'nearest_64_ppq': r['nearest_64'],
            'finite_best_ppq': prefix + r['nearest_64'][32:],
            'observed_prefix_with_desktop_tail_ppq': prefix + desktop[key][32:],
        }
        for name, h in cases.items():
            result = oracle.judge(box, h)
            need(r[name] == [result['lower_ppq'], result['upper_ppq']], name)
need(count == 3200 and not records, 'complete comparison')
print('Dense Walsh cross-check passed for all 3200 coordinates and 200 error intervals.')

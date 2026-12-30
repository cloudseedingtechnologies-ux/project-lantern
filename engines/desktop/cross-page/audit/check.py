"""Reproduce the resource/proof audit, separately from any scored panel."""
import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from frontier import ROW, PAGE, NODE, K, check, seal, layout, stride, store, absorb

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('input', type=Path, nargs='?', default=HERE.parent/'input',
                    help='directory containing the original old/ and cobalt/ trees')
parser.add_argument('--quick', action='store_true', help='skip scale runs')
args = parser.parse_args()
base = args.input.resolve()
formal = base/'cobalt/lantern_checks_v2_3'


def digest(blob):
    return sha256(blob).hexdigest()


def pins():
    hashes = {
        'old': 'b9e595da63b84c6326aa2fab11fab801517e3d96d8398eb11477ab248710a54d',
        'cobalt': '2f1ebef9eb909aadd02e17a22c62c00a01357a7aaf08890046d631f05bfeef0d',
    }
    for tag, expected in hashes.items():
        directory = base/tag
        manifest = (directory/'SHA256SUMS').read_bytes()
        check(digest(manifest) == expected, tag+' manifest')
        entries = {name: key for key, name in
                   (line.split(maxsplit=1) for line in manifest.decode().splitlines())}
        files = (list(directory.glob('*.py')) if tag == 'old' else
                 [*formal.rglob('*.lean'), formal/'formal_checks_graph.json',
                  directory/'v2_3_crosspage/run_v2_3_crosspage.py',
                  directory/'v2_3_crosspage/v2_3_crosspage_ablation_and_prospective_receipt.json'])
        for p in files:
            check(digest(p.read_bytes()) == entries[str(p.relative_to(directory))], p.name)
    return hashes


manifests = pins()
os.environ['ASTRA_V22_DIR'] = str(base/'old')
sys.path.insert(0, str(base/'cobalt/v2_3_crosspage'))
import run_v2_3_crosspage as c
import numeric
import referee

rom = c.score.table()
plain = {}
exec(c._TIGHT_KERNEL_SRC, plain)


def lookup(t):
    check(-2048 <= t <= 2048, 'out-of-domain lookup')
    i = 17*(2048+t)
    return int.from_bytes(rom[i:i+17], 'little')


def graph_audit():
    graph = json.loads((formal/'formal_checks_graph.json').read_bytes())
    records = graph['flagships']
    registry = (formal/'Checks.lean').read_text()
    pins = re.findall(r'^#flagship (\S+)', registry, re.M)
    modules = {}
    for path in sorted((formal/'LanternCore').glob('*.lean')):
        text = path.read_text()
        namespace, = re.findall(r'^namespace (\S+)', text, re.M)
        for theorem in re.findall(r'^theorem (\w+)', text, re.M):
            modules[namespace+'.'+theorem] = 'LanternCore.'+path.stem
    check(len(pins) == graph['flagship_count'] == len(records) == len(modules) == 55 and
          sorted(pins) == sorted(modules) == sorted(r['name'] for r in records), 'name parity')
    for r in records:
        ax = set(r['axioms'])
        check(modules[r['name']] == r['module'] and not r['uses_sorryAx'] and
              ax <= {'Classical.choice', 'Quot.sound', 'propext'} and
              (('Classical.choice' in ax) == r['uses_classical_choice']), 'graph metadata')
        if '.V729' in r['module']:
            check(ax == {'Quot.sound', 'propext'}, 'V729 axiom list')
    gates = re.findall(r'^#(\w+_(?:guard|scan|axioms|scan_constructive_modules))$', registry, re.M)
    check(len(gates) == 7 and len(graph['gates']) == 6 and all(graph['gates'].values()),
          'command and export counts')
    return dict(source_and_graph_names=len(modules), claimed_lean=graph['lean_version'],
                graph_sha256=digest((formal/'formal_checks_graph.json').read_bytes()),
                reported_choice_free=sum(not r['uses_classical_choice'] for r in records),
                v729=sum('.V729' in v for v in modules.values()), commands=gates,
                exported_gates=sorted(graph['gates']), lean_run=False,
                table_bits=(241**1028-1).bit_length(),
                stronger_prefix_bits=(1025**1012*769**16-1).bit_length())


def endpoint_audit():
    """Compare with B in one common denominator, at all legal nonknot ticks."""
    count = outward = failures = fixed_failures = interior_failures = 0
    for m in (6, 7):
        g = c.grid(m)
        W = math.prod(128-k for k in g)
        for q in range(-16, 17):
            if not q:
                continue
            R, coeff = plain['prep_B_tight'](lookup, q, g)
            D, scaled, (lower, upper) = numeric.prep_B(lookup, q, g)
            check(D == R*W and scaled == [(a*W, b*W) for a, b in coeff], 'scale')
            for x in range(-128, 129):
                if x in g:
                    left, right = x-1, x+1
                    check(-128 <= left < x < right <= 128 and left not in g and right not in g,
                          'outward knot')
                    a, b = (plain['eval_F_x'](lookup, q, g, R, coeff, y) for y in (left, right))
                    check(plain['hull_F'](lookup, q, g, R, coeff, x, x) ==
                          (min(a[0], b[0]), max(a[1], b[1])), 'knot branch')
                    outward += 1
                    continue
                lo, hi = plain['eval_F_x'](lookup, q, g, R, coeff, x)
                sl, sh = plain['eval_F_x'](lookup, q, g, D, scaled, x)
                bad = not lower <= lo*W <= hi*W <= upper
                failures += bad
                interior_failures += bad and abs(x) < 128
                fixed_failures += not lower <= sl <= sh <= upper
                count += 1
    check((count, outward, failures, interior_failures, fixed_failures) == (15968, 480, 128, 0, 0),
          'endpoint results')
    return dict(legal_off_knot=count, legal_on_knot=outward, outside_global=failures,
                interior_outside=interior_failures, W_scaled_outside=fixed_failures)


def physical_distances():
    # Check actual paired rows, including rows at identical within-page offsets.
    total = {}
    for name, family, m, rows, queries in c.prospective_suite():
        if family != 'dist_zero':
            continue
        tag = (1, 3, 7, 8, 15)[int(name[-2:]) % 5]
        occurrences = total.setdefault(tag, {})
        for p in range(8):
            t = 8+((p+tag) % 8)
            for i in range(PAGE):
                k, a, b, d, e = rows[p*PAGE+i]
                check(rows[t*PAGE+i] == (k, -a, -b, -d, -e), 'separation pairing')
            occurrences[t-p] = occurrences.get(t-p, 0)+1
    return total


def width_audit():
    result = {}
    n = 1 << 20
    for m in (6, 7):
        g = c.grid(m)
        bound = [128*n*max(abs(math.prod(x-u for u in g[:j])) for x in range(-128,129))
                 for j in range(m+2)]
        sizes = [b.bit_length()+1 for b in bound]
        check(max(sizes[:5]) <= 64 and max(sizes[5:]) <= 96, 'root bound')
        result[m] = sizes
    for h in range(13):
        count = 128 << h
        peak = memoryview(bytearray(K*stride(h)))
        left = memoryview(bytearray(20*K)).cast('i')
        for slot, val in enumerate((count, count*128, -count*128, 1, -1)):
            left[5*256+slot] = val
        store(peak, h, left)
        right = memoryview(bytearray(20*K)).cast('i')
        absorb(peak, h, right)
        check(left == right, 'level round trip')
        absorb(peak, h, right)
        check(all(b == 2*a for a,b in zip(left, right)), 'in-place carry extrema')
        left[5*256+1] += 1
        try:
            store(peak, h, left)
        except ValueError:
            continue
        raise ArithmeticError('out-of-range sum accepted')
    return dict(max_signed_bits_by_order=result, peak_extrema_levels=13,
                zero_or_non_power_rejected=invalid_pages())


def invalid_pages():
    bad = (0, 3, 8193, 16384)
    for p in bad:
        try:
            layout(p)
        except ValueError:
            continue
        raise ArithmeticError('invalid pages accepted')
    return list(bad)


def construct(raw, m, root_only):
    """Raw source and emitted outputs are external to algorithmic scratch."""
    w = PAGE*ROW.size
    pages, rem = divmod(len(raw), w)
    check(not rem, 'truncated page')
    source = memoryview(raw)
    def fill(p, target):
        target[:] = source[p*w:p*w+w]
        return w
    result = bytearray(NODE if root_only else (2*pages-1)*NODE)
    seen = set()
    def emit(i, record):
        check(1 <= i <= len(result)//NODE and i not in seen, 'heap index')
        result[(i-1)*NODE:i*NODE] = record
        seen.add(i)
    stats = seal(pages, m, fill, emit, root_only=root_only)
    check(len(seen)*NODE == len(result), 'missing nodes')
    return stats, result


def independent_root(raw, m):
    """Independent of the compact sealer. Use one global grouping and the source encoder."""
    grouped = [None]*K
    for key, a, b, d, e in ROW.iter_unpack(raw):
        idx = key+128
        n, x, y, z, t = grouped[idx] or (0, 0, 0, 0, 0)
        grouped[idx] = (n+1, x+a, y+b, z+d, t+e)
    geom = c._encode_block(grouped, c.grid(m), m, True)
    return c.encode(geom, c.plan_tight(m))


def regular(raw, m, tree, q, pages, node_cap=15):
    r = c.read_tight(rom, raw, q, m, tree, num_pages=pages, node_cap=node_cap)
    ref = referee.reference(ROW.iter_unpack(raw), q)
    c.score.valid(r['trace'], ref)
    check(r['status'] == 'YES' and r['reason'] == 'root' and r['visits'] == [1] and
          not r['opens'] and r['attempts'] == 1 and r['words'] == r['trace'][0]['words'],
          'expected root pass')
    return r


def cases16():
    hashes = {}
    knot_checks = 0
    for m in (6, 7):
        g = c.grid(m)
        examples = dict(
            extrema=[(128, 128, -128, 128, -128)]*2048,
            separated=([(x % 257-128, 1, -2, 3, 4) for x in range(1024)] +
                       [(x % 257-128, -1, 2, -3, -4) for x in range(1024)]),
            edge=[(-128, 1, 0, 0, 0)]*1024+[(128, 1, 0, 0, 0)]*1024,
            knots=[(g[0], 1, 0, 0, 0)]*1024+[(g[-1], 0, 0, 0, 0)]*1024)
        for case, rows in examples.items():
            raw = c.wire(rows)
            stats, tree = construct(raw, m, False)
            original, depth = c.seal_H_mmr(raw, m, True)
            check(tree == original and depth == stats['peak_count'] and
                  tree[:NODE] == independent_root(raw, m), 'all 31 H-Tight nodes')
            hashes[f'{case}_{m}'] = digest(tree)
            v = c.decode(tree[:NODE], c.plan_tight(m))
            if case == 'separated':
                check(v[-2:] == [129, -129], 'zero support')
                other = c.seal_G_tight(raw, m)
                gv = c.decode(other[:NODE], c.plan_tight(m))
                check(gv[-2:] == [-128, 128], 'closed merge must retain support')
            if case == 'knots':
                check(v[-2:] == [g[0], g[0]] and not any(v[-14:-4]), 'zero residual at knots')
                for q in range(-16, 17):
                    if q:
                        r = regular(raw, m, tree, q, 16)
                        check(any(r['words']), 'nonzero knot numerator lost')
                        knot_checks += 1
    return dict(stats=stats, tree_hashes=hashes, full_nodes=31*len(hashes),
                knot_nonzero_queries=knot_checks)


def counterexample():
    m, q = 6, 1
    rows = [(-128, 1, 0, 0, 0)]*1024+[(128, 1, 0, 0, 0)]*1024
    raw = c.wire(rows)
    H, _ = c.seal_H_mmr(raw, m, True)
    B, _ = c.seal_H_mmr(raw, m, False)
    rt = regular(raw, m, H, q, 16)
    rb = c.pilot.read(rom, raw, q, 'B', m, B)
    ref = referee.reference(rows, q)
    c.score.valid(rb['trace'], ref)
    old, new = rb['trace'][0]['box'], rt['trace'][0]['box']
    g = c.grid(m)
    D, scaled, _ = numeric.prep_B(lookup, q, g)
    fixed = plain['moment_tight'](lookup, c.decode(H[:NODE], c.plan_tight(m)), q, g, (D, scaled))
    check(old == fixed and rb['status'] == 'YES' and rb['words'] == rt['words'], 'same decision')
    change = [(a-l, h-b) for (a,b),(l,h) in zip(old, new)]
    check(change == [(227328,227328)]*2 + [(0,0)]*3, 'widening')
    return dict(degree=m, query=q, stack_box=old, tight_box=new,
                outward_change_q128=change, words=rt['words'], W_matches_stack_on_example=True)


def zero_hold():
    # A legally sealed zero for which the mass enclosure crosses through zero.
    m, q = 6, 16
    left = [(-128,1,0,0,0)]*127 + [(128,1,0,0,0)]
    right = [(k,-v,0,0,0) for k,v,*_ in left]
    rows = left*8 + right*8
    raw = c.wire(rows)
    buf, _ = c.seal_H_mmr(raw, m, True)
    check(c.decode(buf[:NODE], c.plan_tight(m))[-2:] == [129,-129], 'empty support')
    r = c.read_tight(rom, raw, q, m, buf)
    ref = referee.reference(rows, q)
    c.score.valid(r['trace'], ref)
    D = r['trace'][0]['box'][0]
    check(ref.zero and D[0] < 0 and r['status'] == 'HOLD' and r['reason']=='structural_cap',
          'legal counterexample')
    # Isolated experiment. Execute a fresh metered kernel in memory and restore it.
    # The physical lower bound n*2^122 in Q128 follows from exp(4)<64.
    anchor = '    return out\n\ndef direct('
    addition = '    out[0] = (max(out[0][0], v[0] << 122), out[0][1])\n'
    check(c._TIGHT_KERNEL_SRC.count(anchor) == 1, 'mass floor insertion point')
    import ast
    source = c._TIGHT_KERNEL_SRC.replace(anchor, addition+anchor)
    prog = ast.parse(source)
    for i, node in enumerate(prog.body):
        if isinstance(node, ast.FunctionDef):
            prog.body[i] = c.meter.Instrument().visit(node)
    original = c.TightMeter._CODE
    try:
        c.TightMeter._CODE = compile(ast.fix_missing_locations(prog), 'floor.py', 'exec')
        new = regular(raw, m, buf, q, 16)
    finally:
        c.TightMeter._CODE = original
    check(new['words'] == (0,)*4 and new['trace'][0]['box'][0][0] == (2048 << 122), 'positive floor')
    return dict(raw_sha256=digest(raw), degree=m, query=q, zero_target=ref.zero,
                original_status=r['status'], original_reason=r['reason'],
                original_d_q128=D, credits=r['credits'], visits=r['visits'], opens=r['opens'],
                trace_steps=len(r['trace']), floor_code=addition.strip(),
                diagnostic_status=new['status'], diagnostic_words=new['words'],
                diagnostic_credits=new['credits'], floor_source_sha256=digest(source.encode()))


def invalid_sentinel():
    # Deliberately alter one metadata field in a valid root. This is outside the sealed model.
    m = 6
    rows = [(-1,1,0,0,0), (1,1,0,0,0)]*1024
    raw = c.wire(rows)
    buf, _ = c.seal_H_mmr(raw, m, True)
    intact = regular(raw, m, buf, 1, 16)
    changed = bytearray(buf)
    off = sum(c.plan_tight(m))-4
    changed[off:off+2] = (2).to_bytes(2, 'little', signed=True)  # [2,1] reversed
    r = c.read_tight(rom, raw, 1, m, changed)
    check(r['status'] == 'YES' and not any(r['words']) and
          referee.reference(rows,1).check(r['words'])[0] == 'NO', 'unbound input control')
    changed[off:off+4] = (129).to_bytes(2, 'little', signed=True)+(-129).to_bytes(2, 'little', signed=True)
    forged = c.read_tight(rom, raw, 1, m, changed)
    check(forged['status'] == 'YES' and not any(forged['words']), 'canonical sentinel control')
    return dict(trusted_words=intact['words'], corrupted_words=r['words'],
                forged_canonical_sentinel_words=forged['words'],
                corrupted_verdict='NO', deliberately_invalid=True)


def scale_input(case):
    # Resident test fixture, outside the algorithm's scratch. Match Cobalt lines 580–599.
    n = 8192*PAGE
    if case == 'extrema':
        return ROW.pack(128, 128, -128, 128, -128)*n
    raw = bytearray(n*ROW.size)
    for p in range(8192):
        pair = p % 4096
        sign = 1 if p < 4096 else -1
        st = (pair*2654435761+17) % (1 << 32)
        for t in range(PAGE):
            st = (st*1664525+1013904223) % (1 << 32)
            key = ((st >> 16) % 257)-128
            a = sign*((st >> 8) % 241-120)
            b = sign*(st % 241-120)
            d = sign*(((st >> 12)^pair) % 241-120)
            e = sign*(((st >> 4)^t) % 241-120)
            if case == 'signal' and p == t == 0:
                a += 1 if a < 120 else -1
            ROW.pack_into(raw, (p*PAGE+t)*ROW.size, key, a, b, d, e)
    return raw


def scale():
    source = json.loads((base/'cobalt/v2_3_crosspage/v2_3_crosspage_ablation_and_prospective_receipt.json').read_bytes())
    results = {}
    for case in ('extrema', 'zero', 'signal'):
        raw = scale_input(case)
        stats, root = construct(raw, 7, True)
        check(root == independent_root(raw, 7), 'scale root bytes')
        fields = c.decode(root, c.plan_tight(7))
        check(fields[0] == 1048576 and len(root) == 512, 'scale root count')
        record = dict(raw_sha256=digest(raw), root_sha256=digest(root), first_fields=fields[:5],
                      ranges=fields[-4:], payload=sum(c.plan_tight(7)), stride=NODE)
        if case == 'extrema':
            check(fields[1:5] == [1 << 27, -(1 << 27)]*2, 'extreme sums')
        else:
            original = source['streaming_1m_scale_test'][case+'_1M_sep4096']['metered_credits']
            observed = []
            for q, cost in zip((-16,-4,4,16), original, strict=True):
                r = regular(raw, 7, root, q, 8192, node_cap=1)
                check(r['credits'] == cost+25 and bool(any(r['words'])) == (case == 'signal'),
                      'scale accounting or result')
                observed.append(dict(q=q, words=r['words'], upper=r['trace'][0]['upper'],
                                     source_kernel=cost, reader=r['credits']))
            record['queries'] = observed
        results[case] = record
        del raw
    return dict(stats=stats, cases=results)


report = dict(manifest_sha256=manifests, graph=graph_audit(), endpoints=endpoint_audit(),
              rotations=physical_distances(), widths=width_audit(), frontier16=cases16(),
              widening=counterexample(), zero_hold=zero_hold(), invalid_sentinel=invalid_sentinel())
if not args.quick:
    report['frontier8192'] = scale()
print(json.dumps(report, sort_keys=True, indent=2, allow_nan=False))

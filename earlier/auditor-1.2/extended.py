"""Optional long synthetic arithmetic differential study. One worker, resumable shards.

Run from the release root. All files are written under --out, external to the release.
The integrity digest is local consistency evidence only. A held, external receipt
is required to establish an independent reference for an existing run.
"""
from pathlib import Path
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import argparse
import datetime
import json
import os
import struct
import sys
import time

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT/'src'), str(ROOT/'tests')]
import numerics as n
import toy
import oracle12

FAMILIES = ('row', 'cancellation', 'words', 'edge', 'completion', 'constant')
ROUTES = ('active','dense')
SHARD = 1024
BANDS = 65536 // SHARD
STRATA = len(FAMILIES)*4*len(ROUTES)
SHARDS = BANDS*STRATA
FIELDS = ('error2','h2','target2','deficit','term2','terms','decision','fp','expected_label','received_label')
SOURCES = ('extended.py','src/numerics.py','src/toy.py','tests/oracle12.py')


def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(',',':'), allow_nan=False).encode('ascii')


def hash_bytes(b):
    return sha256(b).hexdigest()


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def plan():
    return dict(version='arithmetic-differential/1', words=65536, families=list(FAMILIES),
                routes=list(ROUTES), variants=4, shard_size=SHARD, shards=SHARDS, fields=list(FIELDS),
                seed='deterministic affine permutations and 16-bit encodings, no RNG',
                sources={k:hash_bytes((ROOT/k).read_bytes()) for k in SOURCES})


def order(shard):
    # Interleave every stratum in each round. Reverse six band bits for early edge coverage.
    band, rem = divmod(shard, STRATA)
    family, variant = divmod(rem//2, 4)
    return FAMILIES[family], variant, ROUTES[rem%2], int(f'{band:06b}'[::-1],2)*SHARD


def signed(x):
    return ((x+32768) & 65535)-32768


def input_bytes(rows):
    return struct.pack('<256h', *(x for r in rows for x in r))


def build(family, variant, route, code):
    """All four Q8 rows, consumer bytes and signed delta. Each code lies in [0,65535]."""
    if not (type(code) is int and 0<=code<65536 and variant in range(4) and route in ROUTES):
        raise ValueError('unregistered test')
    v = code-32768
    dense = route=='dense'
    shift = 0
    if family == 'row':
        # Every i16 in every coordinate of the selected row, other three rows fixed.
        rows = [[signed(16001*i + 977*j - 14871) for j in range(64)] for i in range(4)]
        rows[variant] = [signed(v*(2*j+1)+j*113) for j in range(64)]
    elif family == 'cancellation':
        # 4a + 2b + c leaves exactly 0, +1, -1, or alternating signed tiny residuals.
        x = [signed(v*(2*j+1)+41*j) for j in range(64)]
        a = [z//4 for z in x]
        c0 = [(z%4)*203 - 301 for z in x]
        b = [-2*i+j for i,j in zip(a,c0)]
        c = [-2*k + (0,1,-1,(-1 if j%2 else 1)*(j+1))[variant] for j,k in enumerate(c0)]
        rows = [a,b,c,x]
    elif family == 'words':
        # One substituted half word. All signs, subnormals, infinities and NaN payloads.
        rows = [[signed(911*i+193*j-4096+variant*4553) for j in range(64)] for i in range(4)]
    elif family == 'edge':
        # Exact uniform target. Test nearest half at 90%/110% and one word beyond it.
        rows = [[v if j%2==0 else -v if v!=-32768 else v for j in range(64)]]*4
    elif family == 'completion':
        first = (-32768,32767,0,404)[variant]
        rows = [[signed(127*j-3000+37*k) for j in range(64)] for k in range(4)]
        rows[2][1] = first
        shift = v-first
    elif family == 'constant':
        # Ideal normalized attention returns the common row for every mask-preserving case.
        row = [signed((2*j+1)*v + 7919*variant*(j+1)) for j in range(64)]
        rows = [row,row,row,[signed(13*v+variant+j) for j in range(64)]]
    else:
        raise ValueError('unknown family')
    b = input_bytes(rows)
    baseline = toy.run(b, dense)
    if family == 'words':
        at = 2*(0,1,32,63)[variant]
        out = baseline[:at] + struct.pack('<H',code) + baseline[at+2:]
    elif family == 'edge':
        scale = 9 if variant%2==0 else 11
        # This defines candidate bytes only. The verdict uses exact arithmetic.
        def word(x):
            p = struct.unpack('<H',struct.pack('<e',x*scale/2560))[0]
            if variant>=2:
                p = (p+1) if scale==11 else (p-1 if p&32767 else p)
            return p
        out = struct.pack('<64H',*[word(t) for t in rows[0]])
    else:
        out = baseline
    return b,out,shift,baseline


def ref_case(i, err2):
    floor = (n.root_upper(err2)*2**24).numerator
    k = floor-int(Fraction(floor, 2**24)**2>err2)
    lo, hi = str(Fraction(k,2**24)), str(Fraction(floor,2**24))
    return (None, ['0',hi], [lo,hi], [str(Fraction(floor+1,2**24)),'10000000'],
            ['0',str(Fraction(k-1,2**24))] if k>0 else ['1','1'],
            ['1','0'], ['-1','10'], ['2/4','3'])[i%8]


def exercise(family, variant, route, code, counts, digest, examples):
    b,out,shift,baseline = build(family,variant,route,code)
    digest.update(b+out+struct.pack('<i',shift))
    reference_return = oracle12.expected_output(b,route)
    if baseline != reference_return:
        raise ArithmeticError('producer and integer bit model differ')
    nonfinite = family=='words' and (code & 0x7c00)==0x7c00
    if nonfinite:
        for func,args in [(n.analyze,(b,out,route=='dense',shift)), (oracle12.analyze,(b,out,route))]:
            try:
                func(*args)
            except ValueError:
                continue
            raise ArithmeticError('non-finite return accepted')
        counts['rejected_nonfinite'] += 1
        digest.update(b'reject')
        return
    x = n.analyze(b,out,route=='dense',shift)
    # Reference is for the actual input even while the completion changes.
    actual = x if shift==0 else n.analyze(b,out,route=='dense')
    ref = ref_case(code+variant,actual['error2'])
    y = oracle12.analyze(b,out,route,reference=ref,delta=shift)
    for key in FIELDS:
        if x[key]!=y[key]:
            raise ArithmeticError('oracle disagreement in '+key)
    if y['actual_error2']!=actual['error2']:
        raise ArithmeticError('unshifted error mismatch')
    check = n.assess_reference(ref,actual['error2'])
    if check['status']!=y['reference_consistency']:
        raise ArithmeticError('reference disagreement')
    if family=='constant' and route=='dense' and x['decision']!='PASS':
        raise ArithmeticError('dense constant result outside tolerance')
    if family=='cancellation' and variant==0 and x['target2']!=0:
        raise ArithmeticError('nonzero cancellation target')
    if family=='completion' and route=='active' and x['fp']!='PASS':
        raise ArithmeticError('omitted value changed active producer bits')
    counts['finite'] += 1
    counts['exact_'+x['decision']] += 1
    counts['bit_model_'+x['fp']] += 1
    counts['reference_'+check['status']] += 1
    boundary = x['deficit']==0
    if boundary:
        counts['on_boundary'] += 1
    if x['target2']==0:
        counts['zero_target'] += 1
    if x['fp']=='PASS' and x['decision']=='FAIL':
        counts['fp_match_inaccurate'] += 1
    if x['decision']=='PASS' and x['expected_label']!=x['received_label']:
        counts['accurate_label_changed'] += 1
    for k in ('decimal70','decimal120'):
        if x[k]!=x['decision']:
            counts['disagreement_'+k] += 1
            examples.setdefault(k,code)
            if not boundary or x['decision']!='PASS':
                raise ArithmeticError('unexpected rounded diagnostic away from equality')
    digest.update(canonical([str(x['deficit']),x['fp'],x['decision'],x['decimal70'],x['decimal120'],
                            x['expected_label'],x['received_label'],check['status'],
                            [str(v) for v in x['terms'].values()]]))


def compute(shard, width=SHARD):
    if not (0<=shard<SHARDS and 0<width<=SHARD):
        raise ValueError('shard or width')
    family,variant,route,start = order(shard)
    counts = Counter()
    digest = sha256()
    examples = {}
    for index in range(start,start+width):
        try:
            exercise(family,variant,route,index,counts,digest,examples)
        except Exception as error:
            raise RuntimeError((shard,family,variant,route,index,str(error))) from error
    return dict(shard=shard, family=family, variant=variant, route=route, start=start,
                stop=start+width, counts=dict(counts), examples=examples, transcript= digest.hexdigest())


def publish(path, data):
    """Create atomically in the same directory without replacing prior evidence."""
    import tempfile
    path = Path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.pending-',delete=False) as f:
        f.write(canonical(data)+b'\n')
        f.flush()
        os.fsync(f.fileno())
        source = Path(f.name)
    os.link(source,path)
    source.unlink()  # only our own unpublished temporary name, same bytes survive
    fd = os.open(path.parent,os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def read_record(path):
    raw = path.read_bytes()
    record = json.loads(raw)
    if raw!=canonical(record)+b'\n':
        raise ValueError('noncanonical checkpoint '+path.name)
    return record


def load_shard(path, expected, experiment):
    data = read_record(path)
    record = data['record']
    f,v,r,i = order(expected)
    counts = record['counts']
    finite = counts.get('finite',0)
    if (data['digest']!=hash_bytes(canonical(record)) or data['experiment']!=experiment or
        (record['shard'],record['family'],record['variant'],record['route'],record['start'],record['stop'])!=
        (expected,f,v,r,i,i+SHARD) or finite+counts.get('rejected_nonfinite',0)!=SHARD or
        counts.get('exact_PASS',0)+counts.get('exact_FAIL',0)!=finite):
        raise ValueError('invalid or unrelated shard '+path.name)
    return record


def summary(folder):
    data = read_record(folder/'design.json')
    if data!=plan():
        raise ValueError('design or implementation changed')
    experiment = hash_bytes(canonical(data))
    total = Counter()
    grouped = {}
    first = {}
    table = {}
    for path in sorted(folder.glob('shard-*.json')):
        key = int(path.stem.split('-')[1])
        if key in table or not 0<=key<SHARDS or path.name!=f'shard-{key:04d}.json':
            raise ValueError('unexpected shard name')
        row = load_shard(path,key,experiment)
        group = row['family']+'/'+row['route']
        total.update(row['counts'])
        grouped.setdefault(group,Counter()).update(row['counts'])
        for k,code in row['examples'].items():
            first.setdefault(group+'/'+k,[key,code])
        table[key] = hash_bytes(canonical(row))
    return dict(experiment=experiment,complete=len(table)==SHARDS,shards=len(table),
                expected_shards=SHARDS,attempted=len(table)*SHARD,counts=dict(total),
                by_family=grouped,first_diagnostic_disagreements=first,
                shard_root=hash_bytes(canonical(table)),scope='synthetic finite design only')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--start',type=int,default=0)
    p.add_argument('--stop',type=int,default=SHARDS)
    p.add_argument('--resume',action='store_true')
    p.add_argument('--summary',action='store_true')
    options=p.parse_args()
    folder=options.out.resolve()
    if options.summary:
        print(json.dumps(summary(folder),indent=2,sort_keys=True))
        return
    if folder.is_relative_to(ROOT) or not 0<=options.start<options.stop<=SHARDS:
        raise ValueError('choose a new external directory and a valid shard range')
    os.umask(0o077)
    if not options.resume:
        folder.mkdir(mode=0o700)
        publish(folder/'design.json',plan())
    if read_record(folder/'design.json')!=plan():
        raise ValueError('design or source changed, use a new directory')
    experiment=hash_bytes(canonical(plan()))
    print(utc(),sys.version.split()[0],experiment,'shards',options.start,options.stop,flush=True)
    for idx in range(options.start,options.stop):
        target=folder/f'shard-{idx:04d}.json'
        if target.exists():
            if not options.resume:
                raise FileExistsError(target)
            load_shard(target,idx,experiment)
            continue
        t0=time.monotonic()
        row=compute(idx)
        publish(target,dict(record=row,experiment=experiment,digest=hash_bytes(canonical(row))))
        if (idx+1)%16==0 or idx+1==options.stop or idx==options.start:
            print(utc(),'through',idx,'last elapsed',round(time.monotonic()-t0,3),'s',flush=True)
    print(utc(),'verified',summary(folder)['attempted'],'input/output cases',flush=True)


if __name__=='__main__':
    main()

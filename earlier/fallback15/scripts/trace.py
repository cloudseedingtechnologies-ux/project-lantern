"""Closed inputs, no producer code. From the package root use python3 -IBS replay.py."""
from pathlib import Path
from collections import Counter
from fractions import Fraction as F
import csv, io, json, math, re, struct
from sealed import load, pack, sha, save, dump, need, ORIGINAL, AUDIT

CPU = 'TIER2_CPU_B5_CERT'
MACHINES = {'jag':'NVIDIA GeForce RTX 3090', 'cth':'NVIDIA GeForce RTX 3080 Ti'}
EXTRA = {'desktop_exact_referee','rkv_sha256','delivered_z64le_sha256'}
VERSIONS = [('audit_results','v72_3','V72.3-Audit'),
            ('audit_results','v72_4','V72.4-Audit'),
            ('results_v72_4_1','v72_4_1','V72.4.1-Spectral')]
BUILD = '8eea433ccb50058707c926f0caf407773152554623e68b6525f7800ee5391a3b'
PILOT = '0e266c6751a234682e734ee50e928bae0663646dc8ddac382bbac9ee70814f89'
PRIOR = '86131b636d7152dd87945a6dd131590b68ddec5564269d8c094789c18c6fafb5'
HEADER = '4af53063dd77244cbdbc53d13ae0e073a899ba51360d9556b26a496e90b3d997'

def strict(fields):
    obj = dict(fields)
    need(len(obj)==len(fields),'duplicate JSON field')
    return obj

def parse(data):
    return json.loads(data, object_pairs_hook=strict, parse_constant=lambda c:need(False,c))

def read_root(root):
    dr = root/'drive'
    a,b = load(dr)
    c, = dr.glob('Lantern_V72_2_Build5*zip')
    d, = dr.glob('Lantern_V72_4_Pilot*zip')
    c,d = pack(c,BUILD,113),pack(d,PILOT,95)
    captures = parse(a['real_kv_capture/real_kv_manifest.json'])['records']
    files = {m['file']:m for m in captures}
    want = {m['sha256'] for m in captures}
    need(len(want)==len(files)==len(captures)==44,'input identities')
    for n,m in files.items():
        need(re.fullmatch('[a-zA-Z0-9_-]+[.]rkv',n) and re.fullmatch('[a-f0-9]{64}',m['sha256']),'file name or pin')
        need(m['sink']==4 and m['D']==64 and m['T']==m['cold_pages']*128+4 and
             0<m['H_kv']<=m['H_q'] and not m['H_q']%m['H_kv'] and
             m['bytes']==32+128*(m['H_q']+2*m['H_kv']*m['T']),'layout')
    scope={}
    for pin,archive in [(BUILD,c),(ORIGINAL,a),(PILOT,d),(AUDIT,b)]:
        blobs=[k for k,v in archive.items() if k.lower().endswith('.rkv') or v[:4]==b'RKV1' or sha(v) in want]
        need(not blobs,'found input candidate, investigate')
        scope[pin]={'members':len(archive),'internal_sha256':len(archive)-1,'RKV1_candidates':blobs}
    need(c['src/feature_e_build5_engine.hpp']==d['gpu_v72_4/feature_e_build5_engine.hpp']==
         b['gpu_v72_4_1/feature_e_build5_engine.hpp'] and sha(c['src/feature_e_build5_engine.hpp'])==HEADER,'CPU header')
    original = a['gpu_v72_3/lantern_v72_3_gpu.cu']
    audit = b['audit_src/v72_3_perhead_auditor.cu']
    need(b'--dump-perhead' not in original and b'--dump-perhead' in audit,'observer identity')
    def call(src,fn):
        found=re.findall(rb'\b'+fn+rb'\s*\(([^;{}]*?)\)\s*(?:;|\)\s*\{)',src[ src.index(b'uint64_t eval_digest = 0xCBF29CE484222325ULL;',src.index(b'uint64_t total_phys_kv_all')): ][:19000])
        need(len(found)==1,'call identity '+str(fn))
        return re.sub(rb'\s+',b'',found[0])
    calls={}
    for f in [b'run_fast_certified_head_b5', b'run_verified_refinement_head_b5', b'certify_delivered_vector_b5']:
        left=call(original,f)
        need(left==call(audit,f),'different arguments')
        calls[f.decode()]=left.decode()
    need(original== (root/'original/lantern_v72_3_gpu.cu').read_bytes(),'source drift')
    prior=(root/'original/native-fallback-unresolved.csv').read_bytes()
    need(sha(prior)==PRIOR,'prior ambiguity file')
    baseline=list(csv.DictReader(io.StringIO(prior.decode())))
    priorfiles={r['file']:int(r['tier2_flags']) for r in baseline}
    for r in baseline:
        m=files[r['file']]
        need((r['rkv_sha256_reported'],int(r['layer']),int(r['T']),int(r['heads']))==
             (m['sha256'],m['layer_idx'],m['T'],m['H_q']) and
             r['fast_deliveries']==r['refusals']=='UNKNOWN','prior key')
    need(len(priorfiles)==len(baseline)==5 and sum(priorfiles.values())==15,'original population')
    selected={k:files[k] for k in sorted(priorfiles)}
    return a,b,files,selected,priorfiles,dict(pins=scope,argument_lists=calls,header_sha256=HEADER,
        v723_source=sha(original),v723_audit_source=sha(audit),prior_csv_sha256=PRIOR,
        manifest_sha256=sha(a['real_kv_capture/real_kv_manifest.json']))

def key(r): return r['file'],r['layer'],r['head']

def vector(words):
    need(len(words)==64 and all(re.fullmatch('[a-f0-9]{16}',s) for s in words),'word count or syntax')
    return b''.join(bytes.fromhex(s)[::-1] for s in words)

def index(raw,files,engine,machine):
    table,lines={},{}
    for line in raw.splitlines():
        r=parse(line)
        k=key(r); n,l,h=k
        m=files[n]
        need(k not in table and type(l) is type(h) is int and l==m['layer_idx'] and 0<=h<m['H_q'] and
             r['T']==m['T'] and r['fmt']=='BF16' and (r['engine'],r['machine'])==(engine,machine),'identity')
        need(type(r['gpu_certified']) is bool and r['delivered'] is True,'delivery')
        status='STAGE'+str(r['gpu_tier'])+'_CERT' if r['gpu_certified'] else CPU
        need(status==r['final_status'],'route')
        table[k],lines[k]=r,sha(line)
    need(len(table)==sum(m['H_q'] for m in files.values())==626,'coverage')
    return table,lines

def streams(b,files,desc):
    dr,tag,engine=desc
    raw,lines={},{}
    for dev,gpu in MACHINES.items():
        raw[dev],lines[dev]=index(b[dr+'/'+dev+'_'+tag+'_perhead_626.jsonl'],files,engine,gpu)
    refs,_=index(b[dr+'/'+tag+'_exact_referee_626heads.jsonl'],files,engine,MACHINES['jag'])
    need(set(raw['jag'])==set(raw['cth'])==set(refs),'key parity')
    for k,r in refs.items():
        j=raw['jag'][k]; c=raw['cth'][k]
        need(dict(c,machine=j['machine'])==j and j=={x:v for x,v in r.items() if x not in EXTRA},'paired records')
        need(files[k[0]]['sha256']==r['rkv_sha256'] and
             sha(vector(j['delivered_f64_hex']))==r['delivered_z64le_sha256'],'identity or vector mismatch')
        label=r['desktop_exact_referee']
        need(label['status']=='PASS' and label['bits']==64 and re.fullmatch('[0-9a-f]{64}',label['interval_sha256']),'recorded labels')
    return refs,lines

def f32(x): return struct.unpack('>f',struct.pack('>f',x))[0]

def gate(r):
    g=r['gpu_budget']; E,z=g['E_total_hi'],g['h_norm_lo']
    need(r['gpu_all_v_zero'] is r['gpu_poisoned'] is False and
         all(type(x)==float and math.isfinite(x) and 0<x==f32(x) for x in (E,z)),'GPU budget domain')
    # z is already representable. ceil_to_binary32(11E)<=z iff 11E<=z.
    passes=(11*F(E)<=F(z))
    need(passes is r['gpu_certified'],'GPU gate')
    need(r['cpu_b5_attempted'] is r['cpu_b5_certified'] is (not passes) and
         r['cpu_kulisch_attempted'] is r['cpu_kulisch_certified'] is False and
         (passes or r['cpu_kulisch_ran'] is False),'B5 or refinement flags')
    return 11*F(E)/F(z)

def magnitude(w):
    e,t=divmod(w,128)
    return F((128 if e else 0)+t)*F(2)**(max(e,1)-134)

def check_cell(h,z):
    # Test both exact rounding cell edges directly. No intermediate cast of h.
    need(math.isfinite(h) and math.isfinite(z) and f32(z)==z and
         math.copysign(1,h)==math.copysign(1,z),'rounding domain')
    raw=int.from_bytes(struct.pack('>f',abs(z)),'big')
    w=raw>>16
    need(raw%65536==0 and 0<w<0x7f7f and magnitude(w)==abs(z),'nonzero BF16 sample domain')
    twice=2*abs(F(h));mid=magnitude(w)
    lo,hi=magnitude(w-1)+mid,mid+magnitude(w+1)
    need(lo<=twice<=hi and (not w%2 or twice not in (lo,hi)),'outside rounding cell')
    return twice in (lo,hi)

def math_audit(r):
    h=struct.unpack('<64d',vector(r['nominal_f64_hex']))
    z=struct.unpack('<64d',vector(r['delivered_f64_hex']))
    ties=sum(check_cell(x,y) for x,y in zip(h,z,strict=True))
    budget=r['cpu_b5_budget']
    w,a,o=(F(budget['b_'+name+'_hi']) for name in ('weight','arith','output'))
    need(min(w,a,o)>0 and budget['all_v_zero'] is False,'CPU charges')
    err2=sum((F(x)-F(y))**2 for x,y in zip(h,z))
    norm2=sum(F(y)**2 for y in z)
    total=w+a+o
    need(err2<=o**2 and (11*total)**2<=norm2,'output charge or CPU threshold')
    # Prove E/(||z||-E) < 9/4000 by squaring nonnegative quantities.
    # Conditional on the producer's upstream bounds, not an attention measurement.
    need((4009*total)**2 < 81*norm2,'conditional envelope')
    return dict(ties=ties,conversion_squared=str(err2),norm_squared=str(norm2),
        output_charge_squared=str(o*o),sum_charges_exact=str(total),
        movement_pct_display=round(math.sqrt(float(err2/norm2))*100,9))

def table(rows):
    s=io.StringIO()
    writer=csv.DictWriter(s,fieldnames=list(rows[0]),lineterminator='\n')
    writer.writeheader(); writer.writerows(rows)
    return s.getvalue().encode()

def cases(root):
    a,b,files,selected,prior,src=read_root(root)
    refs,lines=streams(b,files,VERSIONS[0])
    counters=Counter()
    rows={}
    for k,r in sorted(refs.items()):
        gate(r)
        if r['gpu_certified']:continue
        rows[k]=r
        counters[k[0]]+=1
    need(dict(counters)==prior,'unresolved file counts')
    return a,b,files,selected,prior,src,refs,lines,rows

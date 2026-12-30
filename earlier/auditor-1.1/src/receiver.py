"""Lantern 1.1 finite numerical receiver. No calls to the fixture producer."""
from functools import lru_cache
from fractions import Fraction as Q
from pathlib import Path
from decimal import Decimal, localcontext
from math import isfinite, isqrt
import hashlib, json, struct, sys

PASS, FAIL, HOLD, NA = 'PASS','FAIL','HOLD','NOT APPLICABLE'
IDS = tuple('q'+str(i) for i in range(6))
ATTEMPTS = dict(zip(IDS,[1,2,2,1,1,1]))
TERMS = ('omitted_mass','score_approximation','decoded_value','exp_evaluation',
         'normalization','hot_accumulation','cold_accumulation','reduction_order',
         'fallback_arithmetic','final_output_rounding')

def encode(x):
    return json.dumps(x,allow_nan=False,sort_keys=True,separators=(',',':')).encode('ascii')

def sha(b):
    return hashlib.sha256(b).hexdigest()

def equal(x,y):
    return encode(x)==encode(y)

def need(x,reason):
    if not x:
        raise ValueError(reason)

def profile():
    here=Path(__file__).parent
    return dict(schema='lantern/1.1',kind='synthetic',run='run-A',trial='trial-1',
        algorithm='two-lane/1',build={'source_sha256':sha((here/'toy.py').read_bytes()),
        'artifact':'toy.py interpreted directly','runtime':'CPython 3.12 or 3.13',
        'flags':'-IBS','device':'simulated CPU'},checker='exact-1.1.0',
        checker_sha256=sha(Path(__file__).read_bytes()),
        shape=[4,64],input_format='i16le Q8 row-major',scores='exp(s * ln 2)',
        score_exponents=[2,1,0,6],mask=[True,True,True,False],
        precision='binary16le',output_shape=[64],stage='consumer',
        contract='L2 exact real <= 1/10 relative, zero exact',
        task='argmax-first-coordinate-on-ties')

def classify(lo,hi):
    need(lo<=hi,'inverted deficit interval')
    return PASS if hi<=0 else FAIL if lo>0 else HOLD

def reference(lo,hi,b):
    need(0<=lo<=hi and b>=0,'invalid reference interval or bound')
    return 'contradiction' if lo>b else 'consistent' if hi<=b else 'unresolved'

def gate(e,h2):
    need(e>=0 and h2>=0,'negative bound')
    return PASS if 121*e*e<=h2 else HOLD

def rational(s):
    need(type(s) is str and len(s)<=100 and all(c in '0123456789-/' for c in s),'rational format')
    q=Q(s)
    need(s==str(q),'noncanonical rational')
    return q

def rawhex(s,n):
    need(type(s) is str and len(s)==2*n and bytes.fromhex(s).hex()==s,'byte encoding/length')
    return bytes.fromhex(s)

def unpack(raw):
    v=struct.unpack('<64e',raw)
    need(all(map(isfinite,v)),'non-finite response')
    return list(map(Q,v))

def sq(v):
    return sum(x*x for x in v)

def root_upper(v2):
    k=isqrt((v2.numerator << 48)//v2.denominator)
    return Q(k+int(k*k*v2.denominator < (v2.numerator<<48)),1<<24)

def round_grid(x,bits):
    return Q(round(x*(1<<bits)),1<<bits)

def rne_half(x):
    # All supported stage values have magnitude below 130, no overflow.
    mag=abs(x)
    bits=24
    for e in range(-14,8):
        if mag>=Q(2)**e:
            bits=10-e
    return round_grid(x,bits)

@lru_cache(maxsize=32)
def analyze(binary,out,dense,delta=0):
    """Compute exact centers at all ten edges, including the final returned bytes."""
    vals=struct.unpack('<256h',binary)
    h=unpack(out)
    truth=[]; ideal=[]; bound2=[Q(0)]*10
    for j in range(64):
        a,b,c=(Q(vals[i*64+j],256) for i in range(3))
        if j==1:
            c+=Q(delta,256)
        full=(4*a+2*b+c)/7
        truth.append(full)
        if dense:
            row=[full]*9+[round_grid(full,16)]
        else:
            u,v=round_grid(a,6),round_grid(b,6)
            w=Q(255,256)
            scale=Q(65536//(4+w),65536)
            hot=4*u*scale
            cold=w*v*scale
            left=round_grid(hot,14)
            right=round_grid(cold,13)
            total=round_grid(left+right,12)
            row=[full,(4*a+2*b)/6,(4*a+b)/5,(4*u+v)/5,
                 (4*u+w*v)/(4+w),hot+cold,left+cold,left+right,total,total]
        ideal.append(rne_half(row[-1]))
        row.append(h[j])
        for k in range(10):
            bound2[k]+=(row[k+1]-row[k])**2
    z=7
    n=[t*z for t in truth]
    error2=sq([x-y for x,y in zip(truth,h,strict=True)])
    deficit=100*sq([x-z*y for x,y in zip(n,h,strict=True)])-sq(n)
    need(deficit==z*z*(100*error2-sq(truth)),'inconsistent arithmetic')
    with localcontext() as ctx:
        ctx.prec=70
        decimal=lambda x: Decimal(x.numerator)/Decimal(x.denominator)
        empirical=100*sq([decimal(x)-decimal(y) for x,y in zip(truth,h)])<=sq(map(decimal,truth))
    argmax=lambda v: max(range(len(v)),key=v.__getitem__)
    rounded=struct.pack('<64e',*ideal)
    return dict(deficit=deficit,error2=error2,h2=sq(h),
        term2=dict(zip(TERMS,bound2)),terms=dict(zip(TERMS,map(root_upper,bound2))),decision=classify(deficit,deficit),
        fp=PASS if out==rounded else FAIL,decimal70=PASS if empirical else FAIL,
        expected_label=argmax(truth),received_label=argmax(h))

def bind(spec,out):
    return dict(spec,output_sha256=sha(out),output_bytes=len(out))

def seal(binding,kind,payload):
    core=dict(binding=binding,proof_kind=kind,payload=payload)
    return dict(core,statement_sha256=sha(encode(core)))

def evidence(spec,binary,out,kind):
    """Construct a replay transcript. Verification uses the captured bytes again."""
    a=analyze(binary,out,spec['route']=='dense')
    if kind=='direct':
        payload=dict(deficit=[str(a['deficit'])]*2,verdict=a['decision'])
    elif kind=='budget':
        payload=dict(terms={k:str(v) for k,v in a['terms'].items()},bound=str(sum(a['terms'].values())))
    elif kind=='finite':
        payload=dict(deficits=[str(analyze(binary,out,False,d)['deficit']) for d in spec['delta_q8']])
    else:
        raise ValueError('unsupported proof type')
    return seal(bind(spec,out),kind,payload)

def verify(spec,binary,out,a,proof,ref):
    if proof is None:
        return dict(certificate=HOLD,reason='missing proof',claim=HOLD)
    kind=proof['proof_kind']
    payload=proof['payload']
    need(equal(proof,seal(bind(spec,out),kind,payload)),'stale proof identity, payload or digest')
    need(kind==spec['registered_kind'],'unregistered proof kind')
    detail=dict(kind=kind)
    if ref is not None and kind!='budget':
        need(type(ref) is list,'reference shape')
        lo,hi=map(rational,ref)
        need(0<=lo<=hi and lo*lo<=a['error2']<=hi*hi,'reference excludes actual error')
        detail['reference_contains_error']=True
    if kind=='direct':
        need(set(payload)=={'deficit','verdict'} and type(payload['deficit']) is list,'interval layout')
        l,u=map(rational,payload['deficit'])
        need(l<=a['deficit']<=u,'deficit excludes actual value')
        verdict=classify(l,u)
        need(verdict==payload['verdict'],'unjustified interval verdict')
        return dict(detail,certificate=HOLD if verdict==HOLD else PASS,claim=verdict)
    if kind=='finite':
        need(spec['route']=='active' and len(spec['delta_q8'])>1 and 0 in spec['delta_q8'],'completion domain')
        ds=[analyze(binary,out,False,d)['deficit'] for d in spec['delta_q8']]
        need(equal(payload,dict(deficits=list(map(str,ds)))),'incomplete or incorrect universal replay')
        return dict(detail,certificate=PASS,claim=classify(max(ds),max(ds)),completion_count=len(ds))
    need(kind=='budget' and set(payload)=={'terms','bound'},'unknown proof or budget layout')
    need(set(payload['terms'])==set(TERMS),'incomplete arithmetic budget')
    need(a['fp']==PASS,'stage chain does not reach these exact return bytes')
    parts={k:rational(v) for k,v in payload['terms'].items()}
    need(all(parts[k]>=0 and parts[k]**2>=a['term2'][k] for k in TERMS),'understated arithmetic contribution')
    total=sum(parts.values())
    b=rational(payload['bound'])
    need(b>=total and b*b>=a['error2'],'claimed bound lacks complete support')
    if ref is not None:
        need(type(ref) is list,'reference shape')
        lo,hi=map(rational,ref)
        detail['reference']=reference(lo,hi,b)
        detail['reference_contains_error']=lo*lo<=a['error2']<=hi*hi
        if not detail['reference_contains_error'] or detail['reference']=='contradiction':
            return dict(detail,certificate=FAIL,reason='contradictory reference',claim=HOLD)
    else:
        detail['reference']='absent'
    decision=gate(b,a['h2'])
    return dict(detail,certificate=decision,claim=decision,bound=str(b),sum_terms=str(total))

def check(spec,record,observed):
    """No proof status is used to decide numerical truth."""
    d=dict(identity=HOLD,agreement=HOLD,numerical=HOLD,certificate=HOLD,claim=HOLD,downstream=HOLD)
    if record is None:
        return dict(d,reason='missing head')
    try:
        need(type(record) is dict and set(record)<=set(('spec','input','output','proof','task_label')),'record layout')
        need(equal(record['spec'],spec),'registration mismatch')
        b=rawhex(record['input'],512)
        need(sha(b)==spec['input_sha256'],'input mismatch')
        origin=struct.unpack_from('<h',b,258)[0]
        need(all(-32768<=origin+t<=32767 for t in spec['delta_q8']),'inadmissible completion')
        d['identity']=PASS
    except (TypeError,KeyError,ValueError) as exc:
        return dict(d,identity=FAIL,reason=str(exc))
    if observed is not None and type(observed) is not dict:
        return dict(d,agreement=FAIL,reason='malformed consumer capture')
    if record.get('output') is None:
        return dict(d,reason='missing return')
    try:
        out=rawhex(record['output'],128)
        captured=bind(spec,out)
        if observed is not None:
            d['agreement']=PASS if (type(observed) is dict and set(observed)<= {'capture','reference'}
                                   and equal(captured,observed.get('capture'))) else FAIL
        a=analyze(b,out,spec['route']=='dense')
    except (TypeError,KeyError,ValueError,AttributeError) as exc:
        return dict(d,agreement=FAIL,numerical=FAIL,certificate=FAIL,reason=str(exc))
    d.update(numerical=a['decision'],specified_fp=a['fp'],decimal70=a['decimal70'],
             error2=str(a['error2']),deficit=str(a['deficit']),label=a['received_label'],target=a['expected_label'])
    if spec['task'] is None:
        d['downstream']=NA
    elif 'task_label' in record:
        d['downstream']=PASS if equal(record['task_label'],d['label']) and d['label']==d['target'] else FAIL
    try:
        d.update(verify(spec,b,out,a,record.get('proof'),(observed or {}).get('reference')))
    except (TypeError,KeyError,ValueError,ArithmeticError,AttributeError) as exc:
        d.update(certificate=FAIL,reason=str(exc))
    d['certified_numerical_acceptance']=all(d[k]==PASS for k in ('identity','agreement','numerical','certificate','claim'))
    return d


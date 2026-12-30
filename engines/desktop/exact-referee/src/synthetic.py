"""Exact comparator controls, including order-sensitive binary64 reporting."""
import hashlib,struct,math,sys,os,json,itertools,zipfile
from pathlib import Path
from fractions import Fraction as F
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from referee import need,store,sha,group,project,decision,decode,FORMATS,bound,SCORE,ratios,sign

def jsonbytes(x):return (json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
def bf(v):
    w=struct.pack('<f',v)
    need(w[:2]==bytes(2) and F(v)==F(struct.unpack('<f',w)[0]),'exact BF16 fixture required')
    return w[2:]
def fields(m,count=64):
    x=bytearray(2*count)
    for i,v in m.items():
        need(0<=i<count,'component range')
        x[2*i:2*i+2]=bf(v)
    return bytes(x)
def one(q,k,v):
    return fields(q)+fields(k,132*64)+fields(v,132*64)
def frame(x):
    need(len(x)==33920,'BF16 shape')
    return struct.pack('<4s7I',b'RKV1',132,1,1,64,0,4,1)+x
def array(vec):
    z=[0]*64
    for i,v in vec.items():z[i]=v
    return struct.pack('<64d',*z)
def host(src,z):
    # Serial binary64 model for equal scores. No nontrivial exponential calls.
    vs=[struct.unpack('<f',b'\0\0'+w)[0] for (w,) in struct.iter_unpack('<2s',src[128+132*128:])]
    y=[0.0]*64
    for j,x in enumerate(vs):y[j%64]+=(1.0/132)*x
    e2=n2=0.0
    for a,b in zip(y,struct.unpack('<64d',z),strict=True):
        e2+=(b-a)*(b-a);n2+=a*a
    ey=math.sqrt(n2);err=math.sqrt(e2)
    s=err/ey if ey>0 else err
    return dict(reference=[(j,v.hex()) for j,v in enumerate(y) if v],relative_or_absolute=s.hex(),
                with_slack='PASS' if s<=0.10+1e-12 else 'FAIL',
                without_slack='PASS' if s<=0.10 else 'FAIL')
def independent(src,z):
    # Second rational test, uniform only. No exponent grouping or dyadic integer decoder.
    ys=[F(0)]*64
    for j,(w,) in enumerate(struct.iter_unpack('<2s',src[128+132*128:])):
        ys[j%64]+=F(struct.unpack('<f',b'\0\0'+w)[0])/132
    a=[F(v) for v in struct.unpack('<64d',z)]
    err=sum((x-y)**2 for x,y in zip(a,ys,strict=True))
    norm=sum(y*y for y in ys)
    return dict(reference=[(i,str(y)) for i,y in enumerate(ys) if y],squared_error=str(err),squared_norm=str(norm),
                actual_relative_squared=str(err/norm) if norm else None,status='PASS' if 100*err<=norm else 'FAIL')
def run(out):
    out.mkdir(mode=0o700)
    cases=out/'fixtures';cases.mkdir()
    rows=[];declared=set()
    def check(tag,v,z,expected,expected_host,uniform=True,q=None,k=None):
        need(tag not in declared,'case identity');declared.add(tag)
        need(uniform==(not q and not k),'domain')
        b=one(q or {},k or {},v);raw=frame(b);z=array(z)
        need(project(raw,0)==b,'RKV projector')
        groups=group(b);verdicts={m:decision(groups,z,m) for m in FORMATS}
        need(all(a['status']==expected for a in verdicts.values()),'exact vote '+tag)
        record=dict(name=tag,rkv1_sha256=sha(raw),stored_bf16_sha256=sha(b),proposed_output_sha256=sha(z),decisions=verdicts)
        if uniform:
            ref=independent(b,z);measure=host(b,z)
            need(ref['status']==expected and measure['with_slack']==expected_host,'reference '+tag)
            record.update(fraction_check=ref,serial_report=measure)
        store(cases/(tag+'.rkv'),raw);store(cases/(tag+'.z64le'),z)
        rows.append(record)
    def cold(xs):return {(4+i)*64:x for i,x in enumerate(xs)}
    for label,xs in [('lost',(2**64,2**10,-2**64)),('kept',(2**64,-2**64,2**10))]:
        check('order-'+label+'-zero',cold(xs),{},'FAIL','PASS' if label=='lost' else 'FAIL')
        check('order-'+label+'-accurate',cold(xs),{0:7.75},'PASS','FAIL' if label=='lost' else 'PASS')
    check('zero-wrong',{},{0:1/16},'FAIL','PASS')
    check('zero-correct',{},{},'PASS','PASS')
    for label,x,need10,loose in [('exact',0,'PASS','PASS'),('inside',2**-30,'PASS','PASS'),
                             ('outside',-2**-30,'FAIL','PASS'),('invisible',-2**-60,'FAIL','PASS'),
                             ('farther',-2**-28,'FAIL','FAIL')]:
        check('upper-'+label,{0:1320,64:x},{0:11},need10,loose)
    check('lower-exact',{0:-1320},{0:-9},'PASS','PASS')
    check('lower-invisible',{0:-1320,64:-2**-60},{0:-9},'FAIL','PASS')
    check('last-coordinate',{0:1320},{0:11,63:2**-60},'FAIL','PASS')
    check('axis-permuted',{63:1320},{63:11},'PASS','PASS')
    check('both-components',{0:792,63:1056},{0:6,63:9},'PASS','PASS')
    # Nonuniform inputs. Reference-model output intentionally omitted.
    check('underflow-zero',{0:1},{},'FAIL',None,False,{0:1},{0:-2048})
    check('underflow-zero-control',{},{},'PASS',None,False,{0:1},{0:-2048})
    check('tilted-cancel',{0:1,64:-1},{},'FAIL',None,False,{0:2**-133},{0:2**-133})
    check('tie-cancel',{0:1,64:-1},{},'PASS',None,False,{0:2**-133},{0:2**-133,64:2**-133})
    # Exponent-pair collisions. A constant value with heterogeneous scores lies at the exact 10% boundary.
    check('many-scores-boundary',{64*i:10 for i in range(132)},{0:11},'PASS',None,False,{0:1},{0:1,64:2})
    # Unsorted metamorphic shifts and row permutations on the same mathematical head.
    shifts=[]
    for s in (0,2**26):
        for perm in itertools.permutations([0,4,131]):
            q={0:1,63:s};k={i*64+63:s for i in range(132)};v={}
            for i,index in enumerate(perm):
                k[index*64]=(0,1,2)[i];v[index*64]=(4,-1,16)[i];v[index*64+62]=(2,16,-1)[i]
            x=one(q,k,v);c=ratios(group(x),decode(array({0:0.8125,62:0.25}),'BF16'))
            shifts.append((sha(x),sha(repr(c).encode()),sign(c)))
    need(len({x[0] for x in shifts})==12 and len({x[1:] for x in shifts})==1,'invariant')
    store(out/'cases.json',jsonbytes(rows))
    store(out/'permutations.json',jsonbytes(shifts))
    # Exercise 2 query heads per KV head and a nontrivial fourth query.
    q=b''.join(fields({0:t}) for t in (0,1,2,3))
    k=b''.join(fields({0:t},132*64) for t in (1,2))
    v=b''.join(fields({0:t},132*64) for t in (3,4))
    multi=struct.pack('<4s7I',b'RKV1',132,4,2,64,3,4,1)+q+k+v
    for i in range(4):
        need(project(multi,i)==one({0:i},{0:1+i//2},{0:3+i//2}),'query group mapping')
    rejections=[]
    def rejects(label,fn):
        try:fn()
        except ValueError as e:rejections.append((label,str(e)))
        else:raise RuntimeError('incorrect acceptance '+label)
    rejects('trailing',lambda:project(multi+b'X',0))
    rejects('truncated',lambda:project(multi[:-1],0))
    rejects('bad page count',lambda:project(multi[:28]+bytes(4)+multi[32:],0))
    rejects('unmapped query',lambda:project(multi,4))
    rejects('nonfinite key even at zero Q',lambda:group(bytes(128)+b'\x80\x7f'+bytes(33790)))
    rejects('missing word',lambda:decode(bytes(504),'FP64'))
    rejects('nonfinite answer',lambda:decode(array({0:float('inf')}),'FP32'))
    rejects('BF16 mismatch',lambda:decode(array({0:1+2**-8}),'BF16'))
    rejects('FP32 mismatch',lambda:decode(array({0:2**-150}),'FP32'))
    rejects('unknown format',lambda:decode(bytes(512),'FP8'))
    need(sign(((0,1),(1,-1)),(128,))[0]=='HOLD','insufficient precision must abstain')
    need(sign(((0,1),(1,-1)))[0]=='FAIL','higher precision')
    many=group(one({0:1},{64*i:i for i in range(132)},{}))
    need(decision(many,bytes(512),'FP64')['status']=='HOLD','cap must abstain')
    need(decision(many,None,'BF16')=={'status':'REFUSAL'},'refusal')
    data=Counter(x['fraction_check']['status']+' / '+x['serial_report']['with_slack'] for x in rows if 'fraction_check' in x)
    store(out/'summary.json',jsonbytes(dict(cases=len(rows),modes=len(FORMATS),orders_and_shifts=len(shifts),
         uniform_exact_then_host=dict(data),rejections=rejections,held_checks=['limited precision','distinct-score cap'],
         native_calls=0,independent_runtime='HOLD',scope='synthetic proposed returns only')))
if __name__=='__main__':
    os.umask(0o077)
    run(Path(sys.argv[1]))

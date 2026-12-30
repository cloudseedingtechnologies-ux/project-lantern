"""Original small cases for a 64-coordinate relative-error reporter.

Only standard-library exact fractions, finite Taylor inequalities and monotone
comparisons are used for numerical labels. All binary words are little-endian.
No candidate, history table or previously assigned numerical grade is read.
"""
from collections import Counter
from fractions import Fraction as Q
from functools import lru_cache
from hashlib import sha256
from itertools import permutations
from pathlib import Path
import json, math, os, struct, sys

D = 64
ZERO = (0.,)*D
MODES = ('FP64','FP32','BF16')
MIN_EXP = {'FP64':-1074,'FP32':-149,'BF16':-133}
MAX_SCALE = {'FP64':1020,'FP32':124,'BF16':124}

def require(cond, message):
    if not cond:
        raise ValueError(message)

def vec(*xs, last=None):
    require(len(xs)+int(last is not None)<=D,'shape')
    return tuple(xs) + (0.,)*(D-len(xs)-(last is not None)) + (() if last is None else (last,))

def pow2(e):
    return math.ldexp(1.,e)

def bits(rows):
    return b''.join(struct.pack('<64d', *v) for v in rows).hex()

def words(h):
    return list(struct.iter_unpack('<64d',bytes.fromhex(h)))

def jsonline(obj):
    return (json.dumps(obj,sort_keys=True,allow_nan=False,separators=(',',':'))+'\n').encode('ascii')

def closed(p, value):
    with p.open('xb') as f:
        f.write(value)
        f.flush()
        os.fsync(f.fileno())
    require(p.read_bytes()==value, 'readback')

def exact_input(x):
    u=float(x)
    require(not math.isfinite(u) or Q(u)==Q(x),'input must widen exactly')
    return u

def fits(x,mode):
    if not math.isfinite(x):
        return False
    if mode == 'FP64':
        return True
    try:
        b=struct.pack('>f',x)
    except OverflowError:
        return False
    return struct.unpack('>f',b)[0]==x and (mode=='FP32' or b[2:]==bytes(2))

def neighbor(x,mode,step):
    require(x>0 and step in (-1,1) and fits(x,mode),'neighbor input')
    if mode=='FP64':
        return math.nextafter(x,math.inf if step>0 else 0.)
    u=int.from_bytes(struct.pack('>f',x),'big')
    u+=step*(1 if mode=='FP32' else 65536)
    return struct.unpack('>f',u.to_bytes(4,'big'))[0]

def dot(a,b):
    return sum((Q(x)*Q(y) for x,y in zip(a,b,strict=True) if x and y),Q(0))

def rational_grade(v,z):
    # Given equal logits, the exact target is sum(V)/T. Clear both denominators.
    s=[sum(map(Q,t),Q(0)) for t in zip(*v,strict=True)]
    error=sum((len(v)*Q(a)-b)**2 for a,b in zip(z,s,strict=True))
    target=sum(t*t for t in s)
    return 'PASS' if 100*error<=target else 'FAIL'

@lru_cache(None)
def half_exp(n):
    # exp(n/2) = exp(1/2)^n, 0 <= n <= 16. In exp(1/2), after
    # term 24 the tail is at most twice the first omitted term.
    require(0<=n<=16,'outside half-step domain')
    lo=sum((Q(1,(1<<k)*math.factorial(k)) for k in range(25)),Q(0))
    hi=lo+Q(2,(1<<25)*math.factorial(25))
    return lo**n,hi**n

@lru_cache(256)
def mean_enclosure(scores,v):
    # Positive weights times signed coordinates, shared positive denominator.
    steps=[2*(s-min(scores)) for s in scores]
    require(all(i.denominator==1 for i in steps),'non-grid score')
    ww=[half_exp(int(i)) for i in steps]
    dl=sum(a for a,b in ww)
    dh=sum(b for a,b in ww)
    out=[]
    for axis in zip(*v,strict=True):
        low=high=Q(0)
        for u,(a,b) in zip(axis,ww,strict=True):
            a,b=sorted((Q(u)*a,Q(u)*b))
            low+=a
            high+=b
        bounds=(low/dl,low/dh,high/dl,high/dh)
        out.append((min(bounds),max(bounds)))
    return tuple(out)

def norm_box(box):
    lo=hi=Q(0)
    for a,b in box:
        require(a<=b,'interval order')
        lo+=max(Q(0),a,-b)**2
        hi+=max(a*a,b*b)
    return lo,hi

def mixed_grade(scores,v,z):
    y=mean_enclosure(scores,v)
    low,high=norm_box(y)
    left,right=norm_box((a-Q(c),b-Q(c)) for (a,b),c in zip(y,z,strict=True))
    if 100*right<=low:
        return 'PASS'
    require(100*left>high,'inconclusive mixed fixture')
    return 'FAIL'

def classify(q,k,v,z,mode,rule):
    if not all(math.isfinite(a) for row in (q,*k,*v) for a in row):
        return 'INVALID'
    if z is None:
        return 'REFUSAL'
    if not all(fits(a,mode) for a in z):
        return 'INVALID'
    scores=tuple(dot(q,x) for x in k)
    if rule=='uniform':
        require(len(set(scores))==1,'expected equal logits')
        return rational_grade(v,z)
    if rule=='group_mean':
        # Every logit group has the same mean vector, so their mixture does too.
        av=[]
        for s in set(scores):
            t=[x for x,r in zip(v,scores,strict=True) if r==s]
            av.append(tuple(sum(map(Q,axis),Q(0))/len(t) for axis in zip(*t,strict=True)))
        require(len(set(av))==1,'varying group mean')
        return rational_grade(v,z)
    if rule=='mixed':
        return mixed_grade(scores,v,z)
    if rule=='tiny':
        # Only row 1 is nonzero. Its magnitude is one. Since e>2,
        # 0 < |y| < 2^-2048. No binary64 word can meet 10%.
        require(len(v)==2 and scores[0]-scores[1]>=2048 and v[0]==ZERO and
                dot(v[1],v[1])==1,'tiny hypotheses')
        return 'FAIL'
    if rule=='monotone':
        # z=11 or 9. All true y are in [9,11]. Relative accuracy requires
        # y>=10 or y<=10 respectively. Determine the side by monotonicity.
        require(len(v)==2 and set(z[1:])=={0} and z[0] in (9,11),'scalar threshold')
        a,b=map(lambda r:r[0],v)
        require(all(r[1:]==ZERO[1:] for r in v) and 9<=a<=11 and 9<=b<=11,'scalar range')
        if a==10:
            side=Q(b)-10
        else:
            require((a,b)==(9,11),'monotone family')
            side=scores[1]-scores[0]
        return 'PASS' if (Q(z[0])-10)*side>=0 else 'FAIL'
    raise ValueError(rule)

def produce():
    rows=[]
    tags=set()
    def put(name,mode,fb,q,k,v,z,rule,want,hard=False):
        require(mode in MODES and fb in (0,1) and name not in tags and name.isascii(),'identity')
        tags.add(name)
        convert=lambda t:tuple(map(exact_input,t))
        q=convert(q);k=tuple(map(convert,k));v=tuple(map(convert,v))
        z=convert(z) if z is not None else None
        require(len(k)==len(v)>0 and all(len(a)==D for a in (q,*k,*v)),'input dimensions')
        require(z is None or len(z)==D,'return dimensions')
        obj=dict(name=name,mode=mode,fallback=fb,q=bits([q]),k=bits(k),v=bits(v),
                 z=bits([z]) if z is not None else None,optional_hold=hard,rule=rule)
        # Derive the grade again from the bytes supplied to the independent evaluator.
        grade=classify(words(obj['q'])[0],tuple(words(obj['k'])),tuple(words(obj['v'])),
                       words(obj['z'])[0] if obj['z'] is not None else None,mode,rule)
        require(grade==want,(name,grade,want));obj['expected']=grade
        rows.append(obj)
    def flat(label,v,z,want,mode='FP64',fb=0):
        put(label,mode,fb,ZERO,[ZERO]*len(v),v,z,'uniform',want)
    for mi,m in enumerate(MODES):
        # 32 signed 6-8 pairs, each with unit change on its second axis.
        # V and z scale together. The last word is moved by one requested step.
        for e in (MIN_EXP[m],-32,0,MAX_SCALE[m]):
            f=pow2(e)
            y=tuple((6,8,-6,-8)[j%4]*f for j in range(64))
            base=tuple((6,9,-6,-9)[j%4]*f for j in range(64))
            for n in (-1,0,1):
                t=9*f if not n else neighbor(9*f,m,n)
                a=base[:-1]+(-t,)
                flat(f'dense-{m}-e{e}-d{n}',[y],a,'FAIL' if n>0 else 'PASS',m,int(n==0))
        for fb in (0,1):
            f=pow2(MIN_EXP[m])
            flat(f'zero-{m}-{fb}',[vec(9),vec(-9)],vec(-0.,last=-0.),'PASS',m,fb)
            flat(f'false-zero-{m}-{fb}',[vec(9),vec(-9)],vec(last=f),'FAIL',m,fb)
            flat(f'boundary-last-{m}-{fb}',[vec(6,8)],vec(6,9,last=f),'FAIL',m,fb)
            flat(f'accurate-last-{m}-{fb}',[vec(last=-10)],vec(last=-11),'PASS',m,fb)
            flat(f'abstain-{m}-{fb}',[vec(3)],None,'REFUSAL',m,fb)
            for s in (-1,1):
                for word,z in [('zero',ZERO),('min',vec(s*f))]:
                    put(f'below-double-{m}-{fb}-{s}-{word}',m,fb,vec(1),
                        [ZERO,vec(-2048)],[ZERO,vec(s)],z,'tiny','FAIL')
        flat(f'abstain-zero-{m}',[ZERO],None,'REFUSAL',m,0)
        for n,vals in enumerate(permutations((2**64,1024,-2**64))):
            # Three high-value tokens with a 4/128 hot/cold split.
            # 1024/132 = 256/33. The rounded proposal 7.75 is accurate.
            ids=(0,3,4) if n%2==0 else (3,4,131)
            v=[ZERO]*132
            for idx,x in zip(ids,vals,strict=True):
                v[idx]=vec(x)
            for label,answer,want in [('good',vec(7.75),'PASS'),('bad',ZERO,'FAIL')]:
                flat(f'order-{m}-{n}-{label}',v,answer,want,m,n%2)
        for i,e in enumerate((-30,-60,-133)):
            for s in (-1,1):
                flat(f'near10-{m}-e{e}-s{s}',[vec(1320 if i==0 else 20),vec(s*pow2(e))]+[ZERO]*(130 if i==0 else 0),
                     vec(11),'FAIL' if s<0 else 'PASS',m,i%2)
        # A different mean per score, all 64 coordinates active.
        offsets=(-3,-1,-1,0,1,2,4)
        vv=tuple(tuple((-1 if j%3==2 else 1)*Q(20+(7*t+3*j)%13,4)
                       for j in range(64)) for t in range(len(offsets)))
        approx=mean_enclosure(tuple(Q(s,2) for s in offsets),vv)
        for n,(delta,e) in enumerate([(0,0),(2**26,-80),(2**26,80)]):
            perm=list(range(len(vv)))
            if n==1:perm.reverse()
            if n==2:perm=perm[2:]+perm[:2]
            q=vec(1,-1,delta)
            k=[vec(1+Q(offsets[i],2),1,delta) for i in perm]
            values=[tuple(x*Q(2)**e for x in vv[i]) for i in perm]
            for tag,mul,expected in [('inside',Q(21,20),'PASS'),('outside',Q(5,4),'FAIL')]:
                proposed=tuple(Q(round((lo+hi)*8*mul),16)*Q(2)**e for lo,hi in approx)
                put(f'mixed-{m}-{n}-{tag}',m,n%2,q,k,values,proposed,'mixed',expected)
        for e in (-133,-56):
            for j,delta in enumerate((-1,0,1)):
                a=pow2(e)
                for z in (9,11):
                    put(f'tied-{m}-{e}-{delta}-z{z}',m,j%2,vec(1,a),[vec(1),vec(1,delta*a)],
                        [vec(9),vec(11)],vec(z),'monotone','PASS' if (z-10)*delta>=0 else 'FAIL')
        for t in (9,11):
            put(f'far-tail-{m}-{t}',m,int(t==9),vec(1),[ZERO,vec(-65536)],
                [vec(10),vec(t)],vec(11),'monotone','FAIL' if t<10 else 'PASS')
        # Equal means at four distinct scores, yet nonconstant V.
        for label,z,want in [('tie',vec(6,-9),'PASS'),('wrong',vec(6,-9,last=1),'FAIL')]:
            k=[];v=[]
            for j,s in enumerate((-3,-1,0,9)):
                for d in (-1,1):
                    k.append(vec(s))
                    v.append(vec(6+j*d,-8-2*j*d,last=d*4))
            put(f'equal-means-{m}-{label}',m,mi%2,vec(1),k,v,z,'group_mean',want)
    # Nonfinite values and final-word precision mismatches must never earn credit.
    for j,a in enumerate((math.nan,math.inf,-math.inf)):
        for field in ('q','k','v','z'):
            bad=vec(last=a)
            put(f'nonfinite-{field}-{j}','FP64',j%2,bad if field=='q' else ZERO,
                [bad if field=='k' else ZERO],[bad if field=='v' else ZERO],
                bad if field=='z' else ZERO,'invalid','INVALID')
    for m,p in [('BF16',8),('FP32',24)]:
        for n,a in enumerate((1+pow2(-p),pow2(MIN_EXP[m]-1),pow2(128))):
            flat(f'precision-{m}-{n}',[vec(last=a)],vec(last=a),'INVALID',m,n%2)
        xmax=(2-pow2(1-p))*pow2(127)
        flat(f'maximum-{m}',[vec(last=xmax)],vec(last=xmax),'PASS',m,1)
    # Keep a short separate optional-precision bucket. HOLD is visible, never PASS.
    for s in (-1,1):
        put(f'stress-subnormal-dot-{s}','FP64',1,vec(1,pow2(-1074)),
            [vec(1),vec(1,s*pow2(-1074))],[vec(9),vec(11)],vec(11),
            'monotone','FAIL' if s<0 else 'PASS',True)
        put(f'stress-huge-shared-dot-{s}','FP64',0,vec(pow2(1023),1),
            [vec(pow2(1023),0),vec(pow2(1023),s)],[vec(9),vec(11)],vec(11),
            'monotone','FAIL' if s<0 else 'PASS',True)
    required=Counter(x['expected'] for x in rows if not x['optional_hold'])
    optional=Counter(x['expected'] for x in rows if x['optional_hold'])
    require(required=={'PASS':104,'FAIL':102,'INVALID':18,'REFUSAL':9},'coverage')
    require(optional=={'PASS':2,'FAIL':2},'stress')
    return rows

def main(dest):
    os.umask(0o077)
    require(not dest.exists() and not dest.is_symlink(),'new destination required')
    data=produce()
    encoded=b''.join(map(jsonline,data))
    require(len(encoded)<15_000_000,'byte budget')
    dest.mkdir(mode=0o700)
    # Pin the emitted vectors, names, order and labels as a regression check.
    require(sha256(encoded).hexdigest()=='f1a5631cadcfd206ded2c261873013a8bf90df51995d4cf759f9a7af621bbc95','generated bytes changed')
    closed(dest/'controls.jsonl',encoded)
    summary=dict(rows=len(data),bytes=len(encoded),sha256=sha256(encoded).hexdigest(),
                 required=dict(Counter(x['expected'] for x in data if not x['optional_hold'])),
                 optional_precision=dict(Counter(x['expected'] for x in data if x['optional_hold'])),
                 rules=dict(Counter(x['rule'] for x in data)),seed=None)
    closed(dest/'summary.json',jsonline(summary))
    print(jsonline(summary).decode(),end='')

if __name__=='__main__':
    if len(sys.argv)!=2:
        raise SystemExit('usage: python3 -IBS controls.py NEW_DIRECTORY')
    main(Path(sys.argv[1]))

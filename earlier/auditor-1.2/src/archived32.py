"""Independent integer replay of Astra's 60 ten-token trials.

This implementation does not import an archive, call a floating exponential, use
decimal arithmetic, or divide the target vector by a weight sum. All binary32
values are represented in signed multiples of 2^-149. See ARCHIVE32.md.
"""
from collections import defaultdict
from functools import cache
from hashlib import sha256
from itertools import combinations_with_replacement
import json
import struct

UNIT=1<<149
GRID=1<<160
MAX=((1<<24)-1)<<253
TOL=100
BASE=1<<32
CAP=2048


def require(ok,detail):
    if not ok:
        raise ValueError(detail)


def bitround(a,b=1):
    """RNE(a/b) in binary32 quantum counts. Finite, integer operands, zero canonical."""
    if b<=0:
        raise ValueError('nonpositive denominator')
    if not a:
        return 0
    raw=abs(a)
    spacing=max((raw//b).bit_length()-24,0)
    modulus=b<<spacing
    q,r=divmod(raw,modulus)
    q+=2*r>modulus or (2*r==modulus and q&1)
    result=q<<spacing
    require(result<=MAX,'binary32 overflow')
    return -result if a<0 else result


def bits(x):
    a=abs(x)
    shift=max(0,a.bit_length()-24)
    require(a<=MAX and a%(1<<shift)==0,'not representable in binary32')
    word=a if a<1<<23 else ((shift+1)<<23)|((a>>shift) & 0x7fffff)
    return word | (int(x<0)<<31)


def value(word):
    e=(word>>23)&255
    require(e<255,'nonfinite return')
    fraction=word&0x7fffff
    magnitude=fraction if not e else (fraction+(1<<23))<<(e-1)
    return -magnitude if word>>31 else magnitude


def encode(row):
    return struct.pack('<64I',*map(bits,row))


def decode(raw):
    return tuple(map(value,struct.unpack('<64I',raw)))


def generate(i):
    """Advance the linear congruential generator in integer domain."""
    require(type(i) is int and 0<=i<60,'trial')
    state=((i+1)*0x9e3779b1)&0xffffffff
    def sample(width):
        nonlocal state
        state=(0x19660d*state+0x3c6ef35f)&0xffffffff
        return (state*width)>>32
    scores=[sample(161)-80 for _ in range(8)]+[sample(25)-(512,256,96,0,768)[i%5] for _ in range(2)]
    values=[[sample(129)+(24*(i%3)-64) for _ in range(64)] for _ in range(10)]
    step=1<<((i//5)%4)
    def quant(x):
        q,r=divmod(x,step)
        return (q+(2*r>=step))*step
    return scores,values,list(map(quant,scores[:8])),[list(map(quant,row)) for row in values[:8]]


@cache
def powers():
    # Alternating Taylor sums of exp(-1/64) bound the exact positive base.
    a,b=1,1
    for k in range(1,23):
        a,b=(64*k)*a+(-1 if k%2 else 1),(64*k)*b
        if k==21:
            low=(a*GRID)//b
    high=-((-a*GRID)//b)
    require(0<low<high<=GRID and high-low<=2,'base enclosure')
    endpoints=[(GRID,GRID)]
    for k in range(CAP):
        l,h=endpoints[-1]
        endpoints.append((l*low//GRID,-((-h*high)//GRID)))
    require(all(0<l<=h<=GRID for l,h in endpoints),'power order')
    return tuple(endpoints)


def weights(scores):
    m=max(scores)
    terms=[]
    for a in scores:
        l,u=powers()[m-a]
        left,right=bitround(UNIT*l,GRID),bitround(UNIT*u,GRID)
        require(left==right>0,'ambiguous binary32 exponential')
        terms.append(left)
    return terms


def leaves(scores,values):
    w=weights(scores)
    terms=[[bitround(t*x,64) for t,x in zip(w,col,strict=True)]
           for col in zip(*values,strict=True)]
    return w,terms


def reduce_left(x):
    result=0
    for p in x:
        result=bitround(result+p)
    return result


def reduce_balanced(x):
    x=list(x)
    while len(x)>1:
        x=[bitround(a+b) for a,b in zip(x[::2],x[1::2],strict=True)]
    return x[0]


def run(w,terms,add=reduce_left):
    den=add(w)
    return tuple(bitround(add(col)*UNIT,den) for col in terms)


def shifted(row):
    return tuple(bitround(y+UNIT//4) for y in row)


def square_coefficients(scores,values,z):
    """Homogeneous signed residual encoded as a polynomial in exp(-1/64)."""
    m=max(scores)
    gaps=[m-a for a in scores]
    require(2*max(gaps)<=CAP,'gap outside registered profile')
    vectors=[[v*(UNIT//64) for v in row] for row in values]
    diff=[[x-y for x,y in zip(v,z,strict=True)] for v in vectors]
    coeff=defaultdict(int)
    def dot(a,b):
        return sum(x*y for x,y in zip(a,b,strict=True))
    for i,k in combinations_with_replacement(range(len(scores)),2):
        coeff[gaps[i]+gaps[k]]+=(1 if i==k else 2)*(100*dot(diff[i],diff[k])-dot(vectors[i],vectors[k]))
    return dict(coeff)


def enclose(coeff):
    lo=hi=0
    intervals=powers()
    for k,c in coeff.items():
        a,b=intervals[k]
        lo+=c*(a if c>=0 else b)
        hi+=c*(b if c>=0 else a)
    require(lo<=hi,'reversed polynomial interval')
    return lo,hi


def sign(interval):
    a,b=interval
    return 'PASS' if b<=0 else 'FAIL' if a>0 else 'HOLD'


def target_label(scores,values):
    """First maximizing coordinate. Identical weighted polynomials give exact ties."""
    m=max(scores)
    cols=list(zip(*values,strict=True))
    winner=0
    for idx in range(1,len(cols)):
        delta=defaultdict(int)
        for j,s in enumerate(scores):
            delta[m-s]+=cols[idx][j]-cols[winner][j]
        lo,hi=enclose(delta)
        if lo>0:
            winner=idx
        elif hi>0:
            raise ValueError('ambiguous target label')
    return winner


def reconstruct(raw):
    require(len(raw)==60*256,'expected 60 complete returns')
    rows=[]
    for i in range(60):
        data=raw[256*i:256*i+256]
        scores,values,t,u=generate(i)
        w,terms=leaves(t,u)
        baseline=run(w,terms)
        offset=shifted(baseline)
        a,b=encode(baseline),encode(offset)
        require(a!=b and data==(b if i%7==0 else a),'scheduled byte discrepancy '+str(i))
        require(decode(data)==(offset if i%7==0 else baseline),'binary32 decoder mismatch')
        def compare(row):
            signed=enclose(square_coefficients(scores,values,row))
            return dict(result=sign(signed),margin=[str(n) for n in signed],label=row.index(max(row)),
                        bytes_sha256=sha256(encode(row)).hexdigest())
        base,forced=compare(baseline),compare(offset)
        observed=forced if i%7==0 else base
        answer=target_label(scores,values)
        require(base['result']!='HOLD' and forced['result']!='HOLD','ambiguous exact result')
        reverse=run(w,terms,lambda xs:reduce_left(reversed(xs)))
        balanced=run(w,terms,reduce_balanced)
        rows.append(dict(trial=i,offset=i%7==0,returned=observed,base=base,forced_shift=forced,
                         target_label=answer,label_match=observed['label']==answer,
                         reverse_changes=sum(a!=b for a,b in zip(reverse,baseline,strict=True)),
                         balanced_changes=sum(a!=b for a,b in zip(balanced,baseline,strict=True))))
    return rows


def evaluate(raw,reference):
    # Read Astra's answers only after the independent calculation has finished.
    rows=reconstruct(raw)
    src=json.loads(reference.read_bytes())
    candidates=[dict(trial=r['trial'],offset=r['offset'],base_ok=r['base']['result']=='PASS',
                     returned_ok=r['returned']['result']=='PASS') for r in rows]
    require(src['returns_sha256']==sha256(raw).hexdigest() and src['rows']==candidates,
            'independent classifications differ from Astra')
    failed=[c['trial'] for c in candidates if c['offset'] and not c['returned_ok']]
    already=[k for k in failed if not candidates[k]['base_ok']]
    changed=[x['trial'] for x in candidates if x['returned_ok']!=x['base_ok']]
    require(failed==src['offset_failed'] and already==[28,42] and changed==[0,7,14,21,35,49,56],
            'offset attribution')
    report=dict(trials=len(rows),binary32_words=64*len(rows),scheduled_bytes_equal=True,
        returned_ok=sum(c['returned_ok'] for c in candidates),base_ok=sum(c['base_ok'] for c in candidates),
        forced_shift_ok=sum(r['forced_shift']['result']=='PASS' for r in rows),
        offset_failed=failed,already_failed=already,changed=changed,
        label_match=sum(r['label_match'] for r in rows),
        label_changed_despite_correct=[r['trial'] for r in rows if r['returned']['result']=='PASS' and not r['label_match']],
        wrong_vector_preserved_label=[r['trial'] for r in rows if r['returned']['result']=='FAIL' and r['label_match']],
        baseline_reverse_changed_words=sum(r['reverse_changes'] for r in rows),
        baseline_balanced_changed_words=sum(r['balanced_changes'] for r in rows))
    require(report['returned_ok']==38 and report['base_ok']==45,'archived totals')
    return dict(summary=report,rows=rows,margin_scale='2^(160+2*149)',scope='ten-token captured synthetic trial recipe')


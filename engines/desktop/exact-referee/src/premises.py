"""Integer diagnostics for page metadata. Hypothetical records only.
Also test the algebraic denominator-factor distinction in exact rationals.
"""
from pathlib import Path
import sys,os,json,struct,math,itertools
from fractions import Fraction as F
sys.path.insert(0,str(Path(__file__).resolve().parent))
from referee import store,need,sha
from synthetic import jsonbytes,bf

def unpack32(word):
    need(0<=word<1<<32,'binary32 word')
    e=(word>>23)&255
    need(e!=255,'nonfinite word')
    return ((((1<<23) if e else 0)+(word&0x7fffff))<<max(e-1,0))*(-1 if word>>31 else 1)
def word(x):
    b=struct.pack('<f',x)
    need(F(struct.unpack('<f',b)[0])==x,'binary32 control exact')
    return int.from_bytes(b,'little')
def ceilword(need_sq):
    need(need_sq>=0,'negative square')
    a,b=0,0x7f7fffff
    if unpack32(b)**2<need_sq:return None
    while a<b:
        m=(a+b)//2
        if unpack32(m)**2<need_sq:a=m+1
        else:b=m
    need(unpack32(a)**2>=need_sq and (a==0 or unpack32(a-1)**2<need_sq),'minimality')
    return a
def hexw(x):return f'{x:08x}' if x is not None else 'NO_FINITE_UPPER'
def inspect_page(v_words,centers,delta):
    """Inputs are raw little-endian bfloat16 V words and binary32 centroid, then a binary32 indicator."""
    data=struct.unpack('<8192H',v_words)
    c=list(map(unpack32,struct.unpack('<64I',centers)))
    accum=[0]*64;r2=0;norm2=0
    for i in range(128):
        row=[unpack32(v<<16) for v in data[64*i:64*i+64]]
        d=[x-y for x,y in zip(row,c,strict=True)]
        accum=[a+b for a,b in zip(accum,d,strict=True)]
        r2=max(r2,sum(x*x for x in d));norm2=max(norm2,sum(x*x for x in row))
    m2=sum(a*a for a in accum)
    need(m2<1<<576,'exact accumulator width')
    d=unpack32(delta)
    # Delta² >= ||sum(V-c)||²/128². Integer ceil is exact for the squared comparison.
    dw=ceilword((m2+16383)//16384)
    return dict(mean_bound_valid=(d>=0 and (128*d)**2>=m2),observed_delta=hexw(delta),
        minimum_delta=hexw(dw),minimum_radius=hexw(ceilword(r2)),minimum_value_norm=hexw(ceilword(norm2)),
        v_sha256=sha(v_words),centroid_sha256=sha(centers),
        sum_squares_units_2pow_minus298=str(m2),mean_squared=str(F(m2,1<<(298+14))))
def inspect_key(k_bits,minimum,step,codes,epsilon):
    k=struct.unpack('<128H',k_bits)
    m,s,eps=map(unpack32,(minimum,step,epsilon))
    need(s>=0 and len(codes)==128,'key geometry')
    value=max(abs(unpack32(v<<16)-m-q*s) for v,q in zip(k,codes,strict=True))
    w=ceilword(value**2)
    return dict(valid=eps>=value,needed=hexw(w),reported=hexw(epsilon),exact_error=str(F(value,1<<149)))
def value_page(rows):
    return b''.join(bf(rows.get((t,c),0)) for t in range(128) for c in range(64))
def controls():
    placeholder=struct.unpack('<I',struct.pack('<f',1e-36))[0]
    if F(unpack32(placeholder),1<<149)<F(1e-36):placeholder+=1
    cases=[
     ('centered', {(0,0):1,(1,0):-1},bytes(256),placeholder),
     ('cancellation', {(0,0):1,(1,0):2**-54,(2,0):-1},bytes(256),placeholder),
     ('same-page-repaired', {(0,0):1,(1,0):2**-54,(2,0):-1},bytes(256),word(2**-61)),
     ('dense', {(i,j):(64 if (i+j)%2 else 65) for i in range(128) for j in range(64)},struct.pack('<64f',*([64.5]*64)),0),
     ('upward-required',{(0,0):1,(0,63):2**-133},bytes(256),word(1/128)),
     ('overflow',{(i,j):float.fromhex('0x1.fep+127') for i in range(128) for j in range(64)},bytes(256),0x7f7fffff)]
    values={n:inspect_page(value_page(rows),center,delta) for n,rows,center,delta in cases}
    need([r['mean_bound_valid'] for r in values.values()]==[True,False,True,True,False,False],'centroid')
    need(values['cancellation']['minimum_delta']==hexw(word(2**-61)) and values['overflow']['minimum_delta']=='NO_FINITE_UPPER','minimum indicator')
    need(values['dense']['minimum_radius']==hexw(word(4)),'radius')
    need(values['upward-required']['minimum_delta']==hexw(word(1/128)+1),'directed rounding')
    k=bf(-2**-60)+bf(255)*127
    keys=[inspect_key(k,word(-2**-60),word(1),bytes([0]+127*[255]),e) for e in (0,word(2**-60))]
    need([r['valid'] for r in keys]==[False,True] and keys[0]['needed']==hexw(word(2**-60)),'key epsilon')
    a=unpack32(word(2**41));b=unpack32(word(2**-133));hi=ceilword(a*a+b*b)
    need(hi==word(2**41)+1,'norm upper')
    return dict(page=values,key=keys,norm=dict(reported=hexw(word(2**41)),minimum_upper=hexw(hi)))
def gate():
    # Algebraic scalar witness. These are real numbers, not a native trace.
    alpha=F(17,16);h=z=F(1);d=F(1,1<<24);dc=F(6,10**8)
    y=alpha*(h+d);B=(alpha-1)*abs(h)+dc
    need(dc>=d and 11*B<z and B<abs(y-z)<=alpha*B and 10*abs(y-z)<=y,'denominator distinction')
    example=dict(alpha=str(alpha),h=str(h),z=str(z),d_actual=str(d),d_allowance=str(dc),B=str(B),true_y=str(y),
                 distance_minus_B=str(abs(y-z)-B),relative_error=str(abs(y-z)/abs(y)))
    # Check both denominator directions on signed, simultaneous E_N, division and casting disturbances.
    counts={'lower_or_equal':0,'higher':0};tight=0;larger=0
    for a,b,c,j,h in itertools.product(range(-6,7),range(-3,4),range(-3,4),range(-3,4),(-3,-1,1,3)):
        alpha=F(64+a,64);r=abs(alpha-1)
        errN,div,cast=[F(x,128) for x in (b,c,j)]
        z=h+cast;y=alpha*(h+div)+errN
        B=abs(errN)+r*abs(h)+abs(div)+abs(cast)
        if 11*B>abs(z):continue
        counts['higher' if alpha>1 else 'lower_or_equal']+=1
        f=max(F(1),alpha)
        need(abs(y-z)<=f*B and 10*f*B<=abs(y) and 10*abs(y-z)<=abs(y),'conditional gate')
        larger+=int(abs(y-z)>B);tight+=int(11*B==abs(z))
    need(tight>0 and larger>0,'boundary examples')
    return dict(example=example,algebraic_controls=counts,at_gate_equality=tight,above_unscaled_distance=larger)
if __name__=='__main__':
    os.umask(0o077)
    out=Path(sys.argv[1]);out.mkdir(mode=0o700)
    store(out/'checks.json',jsonbytes(dict(metadata=controls(),composition=gate())))

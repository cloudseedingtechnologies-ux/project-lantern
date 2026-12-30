"""Read the six calls on each freshly rebuilt page. No supplier checker imports.
Use the power series for exp(+g/128), invert a rational enclosure, then square."""
from fractions import Fraction as Q
from decimal import Decimal, localcontext
from collections import Counter
import struct, sys, json, functools, hashlib
from pathlib import Path

def need(p,label):
    if not p:raise ValueError(label)
def vec(s,n):
    return [Q(x) for x in struct.unpack('<%dd'%n,bytes.fromhex(s))]
def bf16(buf):
    return [Q(struct.unpack('<f',bytes(2)+buf[j:j+2])[0]) for j in range(0,len(buf),2)]
def ceil(q):return -(-q//1)
@functools.cache
def target(g,amplitude):
    need(0<=g<=768 and amplitude>=0,'domain')
    x=g/128
    # After term n=96 the ratios are bounded by x/98 for the tail
    # starting at term 97. Positive terms prevent cancellation.
    term=partial=Q(1)
    for n in range(1,97):
        term=term*x/n
        partial+=term
    rem=term*x/97/(1-x/98)
    scale=1<<1700
    l=scale//(partial+rem)
    u=ceil(scale/partial)
    for _ in range(7):l,u=l*l//scale,(u*u+scale-1)//scale
    need(0<l<=u and (u-l)*(1<<180)<l,'precision')
    return tuple(amplitude*Q(t,131*scale+t) for t in (l,u))
def inputs(I,p):
    q=list(map(Q,struct.unpack('<64f',bytes.fromhex(I[5]))))
    hot=bf16(p[0])
    need(len(hot)==512,'hot')
    v=hot[256:]
    # A pinned identical archive packet is required for the full cold payload.
    # The constant identity does not depend on the logits.
    mean=vec(p[1][26:538].hex(),64)
    if I[1].startswith('constant_'):
        need(v==[1]+[0]*63+([1]+[0]*63)*3 and mean==[1]+[0]*63,'constant')
        return Q(1),Q(1)
    need(not any(v[1:]+mean+hot[64:256]) and p[2]==bytes(12352),'tail structure')
    g=-sum(a*b for a,b in zip(hot[:64],q,strict=True))
    return target(g,v[0])
def check(data):
    lines=iter(x.split(' ') for x in data.decode('ascii').splitlines())
    counts=Counter()
    obs={}
    wire=hashlib.sha256()
    for i in range(18):
        I=next(lines)
        need(I[0]=='I' and I[2:5]==['132','1','4'],'fixture')
        wire.update(' '.join(I).encode())
        p=[]
        for j in range(8):
            P=next(lines)
            need(P[:2]==['P',str(j)] and int(P[2])*2==len(P[3]),'packet')
            p.append(bytes.fromhex(P[3]))
            wire.update(' '.join(P).encode())
        l,u=inputs(I,p)
        need(next(lines)[0]=='W','weights')
        for mode in range(3):
            for fb in (1,0):
                R=next(lines)
                need(R[:3]==['R',str(mode),str(fb)] and len(R)==12,'row')
                key=I[1]+'/'+str(mode)+'/'+str(fb)
                need(key not in obs,'identity')
                if R[3]=='0':
                    need(R[4]=='3' and R[-2:]==['-','-'],'refusal')
                    obs[key]=['refused',None,None]
                    counts['refused']+=1
                    continue
                need(R[3]=='1' and R[4] in ('0','1','2'),'acceptance')
                h,z=[vec(t,64)for t in R[-2:]]
                B=vec(R[9],6)[-1]
                need(B>=0 and not any(z[1:]+h[1:]),'vector shape')
                good=9*u<=10*z[0]<=11*l
                need(good or 10*z[0]<9*l or 10*z[0]>11*u,'accuracy indeterminate')
                cover=h[0]-B<=l<=u<=h[0]+B
                need(cover or h[0]+B<l or h[0]-B>u,'containment indeterminate')
                decision='accurate' if good else 'wrong'
                obs[key]=[decision,str(z[0]),cover]
                counts[decision]+=1
                if not cover:counts['pre_miss']+=1
    need(next(lines,None) is None,'extra rows')
    return wire.hexdigest(),dict(counts),obs
def run(folder):
    src='original.txt'
    names=[src,'gap_defaults.txt','tail_defaults.txt','both_defaults.txt','triple_defaults.txt','guard_defaults.txt']
    report={}
    for name in names:
        data=(folder/name).read_bytes()
        digest=hashlib.sha256(data).hexdigest()
        pin,totals,rows=check(data)
        if name==src:
            need(digest=='e4105a76b5a448f59b0fe511899299e00cfa5ef49b4c654f326c50d9b68c6e2b','native transcript')
            orig=rows
            wire=pin
        need(pin==wire and set(rows)==set(orig),'fixture change')
        pairs=Counter(orig[k][0]+' -> '+v[0] for k,v in rows.items())
        report[name]={'sha256':digest,'counts':totals,'changes':dict(pairs),
                      'matching_accurate':sum(v[0]=='accurate' and v[1]==orig[k][1] and orig[k][0]=='accurate' for k,v in rows.items()),
                      'rows':rows}
    a,b=target(Q(712),1<<20)
    need(a>Q(1,1<<1022),'expected normal')
    with localcontext() as ctx:
        ctx.prec=26
        print(json.dumps(dict(results=report,input_id=wire,positive_tail_approx=str(Decimal(a.numerator)/Decimal(a.denominator)),
             target_lower=str(a),target_upper=str(b)),sort_keys=True,indent=2))
if __name__=='__main__':run(Path(sys.argv[1]))

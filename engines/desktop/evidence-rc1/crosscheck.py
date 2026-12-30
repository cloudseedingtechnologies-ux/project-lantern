"""Separate certificate using exact BF16 decoding and the positive Taylor series for exp(+g)."""
from fractions import Fraction as R
from functools import lru_cache
import json, struct, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import reference as ref
from reference import need

@lru_cache(None)
def val(bits):
    e=(bits>>7)&255
    need(e<255,'non-finite BF16')
    sig=(bits&127)+(128 if e else 0)
    return (-1 if bits>>15 else 1)*sig*R(2)**(max(e,1)-134)

@lru_cache(None)
def alt(g):
    # Bounds for exp(+g) from a nonalternating recurrence, then reciprocals.
    p,q=g.numerator,g.denominator
    B=1<<640
    lt=ut=sl=su=B
    for j in range(1,2305):
        lt=lt*p//(j*q)
        ut=(ut*p+j*q-1)//(j*q)
        sl+=lt
        su+=ut
    den=2305*q-p
    need(den>0,'geometric remainder')
    su+=(ut*p+den-1)//den
    return R(B,su),R(B,sl)

@lru_cache(None)
def read128(b):
    return {j:val(w) for j,w in enumerate(struct.unpack('<64H',b)) if w}
def rows(data):
    q=read128(data[:128])
    need(len(data)==265*128,'size')
    v=[];a=[]
    for t in range(132):
        k=read128(data[128*(1+t):128*(2+t)])
        v.append(read128(data[128*(133+t):128*(134+t)]))
        a.append(sum((q[j]*k[j] for j in q.keys() & k.keys()),R(0)))
    return q,a,v
def audit(s,data):
    q,a,v=rows(data)
    high=max(a); gap=[high-x for x in a]
    c,target,w=ref.reference(s)
    sign=(-1 if s['signed'] else 1)
    order=ref.order(s['layout'])
    for t in range(132):
        need(set(v[t])<={c},'other coordinates')
    need(c==(63 if s['signed'] else 0),'coordinate')
    if s['family']=='max':
        m,b=s['m'],s['b']
        de=s['d_exp']; delta=R(2)**(-56+de) if de else R(0)
        need(high==s['S']**2+65536 and gap.count(0)==m,'max logit')
        for pos,t in enumerate(order):
            expected=0 if t<m else (65536-delta if t<m+b else 65536)
            need(gap[pos]==expected and (not expected or expected>65535),'gap')
            need(v[pos].get(c,0)==sign*(1 if t<m else s['v']),'max value')
        # A different, narrower rational estimate, since e>2 and every
        # nonzero gap exceeds 65535. Signed deficit from one is < 2*n/m/H.
        H=1<<3072;n=132-m
        pos=target if sign==1 else (-target[1],-target[0])
        if s['v']==1:need(pos==(1,1),'convex hull identity')
        else:need(pos[0]<1-R(2*n,m*H) and pos[1]==1,'strict signed deficit')
        need(w['max'][0]<R(H,m*H+n) and w['max'][1]==R(1,m),'max weight')
        for typ in ('near','far'):
            need(w[typ][0]==0 and w[typ][1]>R(1,m*H),'small positive weight')
    else:
        t=order.index(0)
        g=R(s['gap']); A=R(s['amplitude'])*sign
        need(gap[t]==g and gap.count(0)==131 and high==0,'tail logit')
        need(v[t].get(c,0)==A and sum(bool(x) for x in v)==int(A!=0),'tail position')
        l,h=alt(g)
        L,H=ref.exp_neg(g)
        need(0<L<l<h<H,'positive-series inclusion')
        x=l/(131+l);y=h/(131+h)
        need(w['tail'][0]<x<y<w['tail'][1],'tail weight')
        need(w['other'][0]<1/(131+h)<1/(131+l)<w['other'][1],'other weight')
        if A:need(target[0]<min(A*x,A*y)<=max(A*x,A*y)<target[1],'signed tail')
        else:need(target==(0,0),'zero tail')
    return gap,v
def run():
    n=0;uniq=set()
    for s in ref.specs():
        data=ref.tensor(s)
        audit(s,data)
        n+=1;uniq.add(ref.sha(data))
    return dict(checked=n,distinct_stored_inputs=len(uniq),agree='PASS',
                alternate_exp={ref.rat(g):ref.interval(alt(g)) for g in ref.GAPS})
if __name__=='__main__':
    print(ref.dump(run()))

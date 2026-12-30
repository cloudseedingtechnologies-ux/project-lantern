"""Two indistinguishable F105 centers across a real 10% boundary, plus controls.

Exact integer fixture, independent Taylor enclosure and a one-shot price diagnostic.
No changes to the full reader, its dispatcher, ROM or arithmetic.
"""
from pathlib import Path
from math import factorial
from collections import Counter
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import need,sha,data,quote,x,sc,ck,spec,fast,BANK
from calls import wave
TERMS=[((16, 12), 101, 1), ((18, 3), 323, 1), ((20, 256), -396, 1), ((21, 8), -29, -1), ((23, 6), -400, 1), ((25, 2), -79, 1), ((27, 4), 49, 1), ((30, 64), -369, 1), ((31, 6), -423, 1)]
REPEAT=(-387, -384, -376, -374, -371, -369, -361, -359, -357, -356, -354, -352, -344, -343, -342, -339, -337, -336, -333, -330, -326, -308, -305, -301, -292, -288, -286, -278, -273, -260, -256, -247, -241, -234, -228, -141, -128, -121, -111, -103, -102, -99, -98, -91, -90, -87, -86, -85, -80, -78, -76, -74, -72, -71, -67, -63, -61, -60, -54, -50, -44, -41, -32, -28, -26, -19, -15, -6, -2, 8, 11, 16, 18, 21, 24, 29, 31, 34, 35, 39, 42, 46, 47, 48, 52, 55, 60, 61, 65, 78, 87, 94, 98, 106, 109, 111, 117, 119, 124, 129, 132, 134, 136, 137, 139, 140, 141, 142, 147, 149, 151, 152, 154, 160, 164, 167, 167, 169, 170, 171, 174, 177, 180, 182, 184, 187, 189, 195, 197, 200, 202, 202, 203, 209, 210, 215, 217, 225, 232, 237, 256, 300, 304, 312, 313, 340, 353, 367)

C=Counter(range(-450,450));C.update(REPEAT);C[0]+=2048-C.total()
def wire(n,side):
    # d times powers of (1-X^j), normalized positive for X>1.
    coeff=Counter()
    for (d,hop),offset,sign in TERMS:
        for j,t in enumerate(wave(d)):
            v=sign*t*(-1)**d
            coeff[offset+j+hop]+=v
            coeff[offset+j]-=v
    p=wave(n)
    for j,t in enumerate(p):
        coeff[450-len(p)+j]+=side*t*(-1)**n
    rows=[]
    for i,c in C.items():
        a=(i+7)//15;b=i-a*15
        q,r=divmod(coeff[i],c)
        for j in range(c):rows.append((a,b,q+int(j<r),0,0,0))
    need(len(rows)==2048 and all(max(map(abs,r))<=128 for r in rows),'wire')
    need(set(coeff)<=set(C)and min(C.values())>=1,'support')
    return rows

# exp(i/512) = T_i / (96! 512^96) + remainder.
# |i|<=450, so the absolute error is <3/97! < 1/96!.
DEG=96
ERR=1<<(9*DEG)
def taylor(i):
    y=f=1
    for j in range(DEG,0,-1):
        f*=512*j
        y=i*y+f
    need(y>ERR and f==ERR*factorial(DEG),'series')
    return y
EX={i:taylor(i)for i in C}
def truth(rows):
    # Units of 2^-133. Exact input value is v/128, scaling the mean by 2^126.
    t=d=r=0
    for a,b,v,u,w,h in rows:
        need((u,w,h)==(0,0,0),'other lanes')
        y=EX[15*a+b];t+=v*y;d+=y;r+=abs(v)
    dl=d-len(rows)*ERR;dh=d+len(rows)*ERR
    tl=(t-r*ERR)<<126;th=(t+r*ERR)<<126
    need(0<dl<dh and 2*tl>dh and 2*th<3*dl,'positive nearest')
    need(11*tl>10*dh,'lower threshold')
    # 9Y-10 changes sign exactly at the upper 10% endpoint for Z=1.
    lo=9*tl-10*dh;hi=9*th-10*dl
    need(lo>0 or hi<0,'undetermined')
    floor=(lo<<160)//(dh if lo>0 else dl)
    ceil=-((-hi<<160)//(dl if hi>0 else dh))
    need(floor+1==ceil and floor*ceil>0,'Q160')
    return dict(verdict='IMPOSSIBLE' if lo>0 else 'YES',margin_Q160=[floor,ceil])

def standalone(obj,reference):
    # Counterfactual scheduling only. Retain the scalar projection, existing
    # dispatch calculation, plus a charged test for at most 2 active lanes.
    s=obj.state;need(obj.route=='Arc12' and not reference['direct'],'prefix')
    m=spec.Meter(24576);op=m.op;rom=spec.Reader(BANK,m)
    if (s.packet[7]>>3) or s.fixed==15:need(x.arc.direct(m,s,15,1)is None,"direct")
    need(m.credits==reference["prefix"],"prefix trace")
    n,ns,fixed=ck.header(s.packet)
    need(not all(op('Eq',v,0)for v in ns),'all zero')
    bins=sc.project(op,s.packet,n,15,1,rom)
    plan,_=sc.reserve(op,n,len(bins),'Lift')
    mask=sc.classes(op,ns,len(bins),True)
    need(plan==(105,)and n==len(bins)==900,'original dispatch')
    a=0
    for mode in mask:
        if op('NotEq',mode,2):a=op('Add',a,1)
    need(op('LtE',a,2),'sparse')
    t,hit=sc.sums(op,bins,rom,348,mask)
    vals=sc.centers(op,t,348)
    guard=[v and not fixed&(1<<j)for j,v in enumerate(hit)]
    z,w,path,risk=sc.decide(op,vals,348,guard,True)
    need(not risk and (not w or w==(1,0,0,0)),'delivery')
    need(m.credits==quote(m.units) and m.credits<=7*n+(7+3*a)*len(bins)+1250+9<=24576,'bill')
    return dict(verdict=z,words=w,method=path,credits=m.credits,units=m.units,width=m.width,
            mult=m.mul_width,loads=rom.count,public_reads=rom.size,mask=mask,center=vals[0])

def go(n,side):
    rows=wire(n,side)
    exact=truth(rows)
    raw=spec.old.pack(rows)
    obj=x.make(raw,1)
    t=x.response(obj,15,1);f=fast.response(obj,15,1)
    need(t==f and data(t)==data(f),'trace')
    need(t['plan']==(105,) and not t['denied'] and 0<t['credits']<=24576,'status')
    expected='YES' if side<0 else 'IMPOSSIBLE'
    need(exact['verdict']==expected,'reference')
    need(t['decision']==('HOLD' if n==32 else expected),'original')
    if n==32:need(t['stages'][0][6]=='overlap' and not t['words'],'honest HOLD')
    y=standalone(obj,t)
    need(y['verdict']==expected,'single-stage diagnostic')
    return dict(order=n,sign=side,wire=sha(raw),exact=exact,original=t,standalone_F348=y)
if __name__=='__main__':
    a,b,c,d=[go(n,s)for n in (32,31)for s in (-1,1)]
    ta,tb=(q['original']['stages'][0] for q in (a,b))
    need(ta[2]==tb[2] and ta[1]!=tb[1],'centers only')
    print(json.dumps([a,b,c,d],indent=2,sort_keys=True))

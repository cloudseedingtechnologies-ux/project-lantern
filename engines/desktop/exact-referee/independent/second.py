"""Distinct rc1 reference by direct numerator and denominator intervals. Data only."""
import io,zipfile,struct,hashlib,sys,os,json,math
from decimal import Decimal,localcontext
from fractions import Fraction as F
from pathlib import Path
from collections import Counter
from functools import lru_cache

def need(c,m):
    if not c:raise ValueError(m)
def H(b):return hashlib.sha256(b).hexdigest()
def take(b,h):
    need(H(b)==h,'digest');return b
def item(b,name):
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        k,=[k for k in z.namelist() if k.endswith('/'+name)]
        return z.read(k)

A='53ce52df0005f512dd751f6daea23175defe4dfe3baaa435c2ea50a9b7f2a917'
B='66f3a5f21b064d6cbe625d168780ca2d866acc7fc9ce5328732d0c122c235e90'
@lru_cache(None)
def weight(g):
    need(g>=0,'negative gap')
    if not g:return F(1),F(1)
    if g>=1200:return F(0),F(1,1<<1200)
    with localcontext() as c:
        c.prec=192
        x=-Decimal(g.numerator)/Decimal(g.denominator)
        need(F(x)==-g,'inexact argument')
        y=x.exp()
        return F(y.next_minus()),F(y.next_plus())
@lru_cache(None)
def ex(g):
    lo,hi=weight(F(g))
    need(float(lo)==float(hi),'exp ambiguity')
    return float(lo)
@lru_cache(None)
def df(i):return struct.unpack('<f',struct.pack('<HH',0,i))[0]
def get(frame):
    a=tuple(map(df,struct.unpack('<16960H',frame)))
    q=[(j,F(t),t) for j,t in enumerate(a[:64]) if t]
    vals=a[8512:]
    axis={i%64 for i,x in enumerate(vals) if x}
    need(len(axis)<=1,'multi axis data')
    k=next(iter(axis),0)
    v=vals[k::64]
    terms=[];fl=[]
    for i in range(132):
        u=F(0);z=0.
        for j,f,d in q:
            x=a[64+64*i+j];u+=f*F(x);z=z+d*x
        terms.append((u,F(v[i])));fl.append(z)
    m=max(t for t,u in terms)
    al=ah=bl=bh=F(0)
    for (s,t),cnt in Counter(terms).items():
        l,h=weight(m-s)
        bl+=cnt*l;bh+=cnt*h
        low,high=sorted((cnt*t*l,cnt*t*h));al+=low;ah+=high
    need(bl>0,'zero denominator')
    ys=[a/b for a in (al,ah) for b in (bl,bh)]
    m=max(fl);exp=[ex(m-d) for d in fl];den=0.
    for e in exp:den+=e
    ref=0.
    for x,w in zip(v,exp,strict=True):ref+=(w/den)*x
    return k,min(ys),max(ys),ref
def score(x,y,info):
    k,l,h,r=info
    v=struct.unpack('<64d',y)
    for f in v:
        if x==0:continue
        a=struct.pack('>f',f)
        need(struct.unpack('>f',a)[0]==f and (x==1 or a[2:]==bytes(2)),'requested format')
    t=F(v[k]);other=sum(F(x)**2 for j,x in enumerate(v) if j!=k)
    P=lambda u:100*((t-u)**2+other)-u**2
    if max(P(l),P(h))<=0:exact='PASS'
    elif P(min(h,max(l,100*t/99)))>0:exact='FAIL'
    else:raise ArithmeticError('inconclusive independent bound')
    norm=math.sqrt(r*r);err=0.
    for j,d in enumerate(v):
        delta=d-(r if k==j else 0.)
        err+=delta*delta
    model=math.sqrt(err)/(norm or 1.)
    if exact=='FAIL' and model<=.10+1e-12:
        need(not any(v) and not l<=0<=h and max(abs(l),abs(h))<F(1,1<<540),'wrong return mechanism')
    return exact,'PASS' if model<=.10+1e-12 else 'FAIL'

def main(zip1,zip2,new):
    m=take(zip1.read_bytes(),A);v=take(zip2.read_bytes(),B)
    with zipfile.ZipFile(io.BytesIO(v)) as z:
        take(z.read('gpu_v72_3/lantern_v72_3_gpu.cu'),'d88cb24daf2d13e2aa6cab8ef7607140c6e1ac888e408b53c4b60d680bd834f7')
    p=item(m,'Lantern-rc2-resume.1.zip')
    z=item(p,'Lantern-Evidence-Auditor-v1.3.0-rc1.zip')
    rr=take(item(z,'evidence/raw.txt'),'8180489322b4b53bf5d5e9bf06b88b9e4fc9c371c9ab6d0bc4e6b3339cd72a66').splitlines(keepends=True)
    need(len(rr)==19*618,'scope')
    rows=[];counts=Counter();failure=Counter();seen=set()
    for i in range(618):
        frame=rr[i*19].split()
        need(frame[:2]==[b'I',str(i).encode()],'test index')
        info=get(bytes.fromhex(frame[-1].decode()))
        for j in range(6):
            b=rr[19*i+9+j];r=b.split()
            need(r[0]==b'R' and list(map(int,r[1:4]))==[i,j//2,1-j%2],'call key')
            verdict=('REFUSAL','NO DELIVERY') if r[4]==b'0' and r[-1]==b'-' else score(j//2,bytes.fromhex(r[-1].decode()),info)
            counts[' / '.join(verdict)]+=1
            if verdict==('FAIL','PASS'):
                failure['reference_zero' if not info[3] else 'reference_nonzero']+=1
                seen.add(i)
            rows.append([H(b),*verdict])
    dig=H(b''.join(bytes.fromhex(h) for h,a,b in rows if (a,b)==('FAIL','PASS')))
    result=dict(diagnostic='Direct rational numerator and denominator enclosures from the archived synthetic BF16 words',
        ordered_raw_hashes_sha256=dig,counts=dict(counts),misses=dict(failure),missed_indices=len(seen),
        raw_votes_sha256=H(json.dumps(rows,separators=(',',':')).encode()))
    with new.open('xb') as f:f.write((json.dumps(result,sort_keys=True,indent=2)+'\n').encode())
    return rows
if __name__=='__main__':
    os.umask(0o077)
    main(*map(Path,sys.argv[1:]))


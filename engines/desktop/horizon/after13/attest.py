"""High-precision verification of the Crest relation packet on free-standing whole wires."""
from pathlib import Path
import sys,lzma,json,hashlib,math
from collections import defaultdict,Counter
from functools import lru_cache
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import crest as c
from crest import need,ck,S
from assay import dumps,fmt,tag
import measure
F=1280;Q=1<<F
@lru_cache(None)
def expbox(r):
    num=den=p=1
    for j in range(1,181):
        s=512*j
        den*=s;p*=r
        num=num*s+p
    # Consecutive tail terms after j=180 are bounded by a geometric series.
    need(2*Q*abs(p*r)<den*512*181,'tail')
    x=(Q*num)//den
    return x-1,x+2
def direction(mag,t):
    lo=hi=0;L,H=expbox(t)
    for s in range(max(mag),min(mag)-1,-1):
        x=mag.get(s,0)*Q
        lo=x+(lo*(L if lo>=0 else H))//Q
        hi=x-((-hi)*(H if hi>=0 else L))//Q
    if all(z==0 for z in mag.values()):
        need(hi==lo==0,'exact')
        return 0
    need(lo>0 or hi<0,'unresolved independent reference')
    return 1 if lo>0 else -1
def raw_rows(raw):
    need(len(raw)==20480 and not any(raw[14336:]),'wire')
    for i in range(0,14336,7):
        w=int.from_bytes(raw[i:i+7],'little')
        row=[((w>>(9*j))&511)-128 for j in range(6)]
        need(w<1<<54 and max(row)<=128,'row')
        yield row
def verify(raw,s):
    rows=list(raw_rows(raw))
    n=p=0
    for j,z,e,a,b,t,bits in S.proofs(s.packet):
        d=defaultdict(int)
        for row in rows:
            k=a*row[0]+b*row[1]
            d[k]+=(row[j+2]<<11)-(z<<e)
        need(sum(d.values())==0 and math.gcd(a,b)==1,'offset')
        for r in range(1,1+16//(abs(a)+abs(b))):
            for i in (r,-r):
                sign=direction(d,i)
                val=0 if not t else (1 if t>0 else -1)*(-1 if t%2 and i>0 else 1)
                if a and b:
                    flips=((bits>>(8*(i<0)))%256%(1<<r)).bit_count()
                else:
                    cuts=[((bits>>h)+32)%64-32 for h in (0,6,12)]
                    flips=sum(1 for k in cuts if k and k*i>0 and abs(k)<=r)
                if flips%2:val=-val
                need(val==sign,('sign',i,val,sign));n+=1
        p+=1
    return n,p
def test(src):
    m=c.Meter(1000000)
    for k in range(-16,17):
        if not k:continue
        (h,l),mask,u=c.factor(m.op,k);lo,hi=expbox(k)
        need(max(abs(p-(((h<<480)+l)<<(F-960)))for p in (lo,hi))<(2<<(F-960)),'Q960 factor')
    print(dumps(dict(factors=32,credits=m.credits,width=m.width,mult=m.mul_width)))
    for name in ('arcs','sky'):
        a=src/('f'+name)
        with lzma.open(a/'wires.xz')as w,lzma.open(a/'ledger.jsonl.xz')as r:
            for info in map(json.loads,(a/'streams.jsonl').read_text().splitlines()):
                H=info['planner']['horizon'];raw=w.read(20480)
                need(c.sha(raw)==info['raw'],'wire')
                ledger=[json.loads(next(r))for _ in range(H)]
                plan,extra=c.make(raw,H)
                if extra is None or not extra['additional']:continue
                seal=plan.state
                need(extra['total']<=1400000 and seal.used<=7680,'setup')
                n,p=verify(raw,seal)
                bare=c.ck.make(raw);ev,notes=S.prepare(bare)
                # An exhausted secondary proof producer must keep the original prefix.
                t,partial=c.extra(bare,ev,notes,ev.fee)
                need(t==ev.seal and partial['additional']==0,'setup refusal')
                a0=c.extra(bare,ev,notes,extra['total'])
                need(a0==(seal,extra),'exact setup budget')
                short,f=c.extra(bare,ev,notes,extra['total']-1)
                need(f['status']=='spent'and len(tuple(S.proofs(short.packet)))<=p,'setup cutoff')
                verify(raw,short)
                stats=Counter()
                source=measure.taylor.Original(measure.independent.pack(raw))
                h=hashlib.sha256()
                for e in ledger:
                    q=e['q'];ref=source.check(*q,None);k=ref['nearest']
                    need(fmt(k)==e['nearest']and ref['feasible']==e['truth'],'reference')
                    for engine in ('Shore','Ripple'):
                        y=plan._replace(policy='Crest'+engine,route=engine)
                        def ask(cost):return c.ask(y,*q,cost)
                        z=ask(24576)
                        item=measure.assess(z,e,ref,k);cuts=measure.probe(z,ask)
                        h.update(bytes.fromhex(tag([z,cuts])))
                        stats[engine+'_'+item['y']]+=1
                        for key in ('miss','sign','cert','v','b'):
                            stats[engine+'_'+key]+=item[key]
                print(dumps(dict(id=info['id'],marginal=seal.light,extra=extra,n=n,p=p,
                    stats=stats,ledger=h.hexdigest())),flush=True)
            need(not w.read() and not r.read(),'exhausted')
if __name__=='__main__':test(Path(sys.argv[1]))

"""Research controls for multiple radial sign changes and support restricted to an affine line."""
from pathlib import Path
from collections import Counter
from fractions import Fraction
import sys,hashlib,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import study,facet,wide,facet_horner,paired_sign,facet_read
from study import check,taylor,words,numeric

def many(n,span):
    f=[1];steps=[]
    for i in range(n):
        def product(j):return [x-y for x,y in zip(f+[0]*j,[0]*j+f)]
        _,u,f=min((sum(map(abs,g)),j,g)for j in range(1,span+1) for g in [product(j)])
        steps.append(u)
    return f,steps
def series():
    y=sum(Fraction(2,(2*j+1)*3**(2*j+1))for j in range(8))
    check(354<512*y and 512*(y+Fraction(9,4*17*3**17))<355,'log2')
def riskgrid():
    f,steps=many(40,16)
    series()
    for u in (90,120,180):
        f=[x-2*y for x,y in zip(f+[0]*u,[0]*u+f)]
    rows=[]
    for i,v in enumerate(f):
        s=i-len(f)//2
        options=[(x,s-3*x)for x in range(-128,129)if abs(s-3*x)<=128]
        k=(i*7)%len(options)
        chosen=options[k:]+options[:k]
        while v:
            q=max(-127,min(127,v));v-=q
            a,b=chosen.pop()
            rows.append((a,b,q,-q,128,0))
    seen={r[:2]for r in rows}
    for k in range(65536):
        if len(rows)==2048:break
        x=(k*173)%256-128;y=(k*19+k//256)%256-128
        if (x,y)not in seen:
            rows.append((x,y,0,0,128,0))
            seen.add((x,y))
    check(len(rows)==len(seen)==2048,'density')
    return rows,steps
def stripe(a,b):
    f,steps=many(45,12)
    rows=[]
    for i,v in enumerate(f):
        t=i-len(f)//2
        while v:
            q=max(-127,min(127,v));v-=q
            rows.append((a*t+3,b*t-4,q,-q,128,0))
    seen={r[:2]for r in rows}
    for k in range(65536):
        if len(rows)==2048:break
        x=(k*173)%256-128;y=(k*19+k//256)%256-128
        if (x,y)not in seen:
            rows.append((x,y,0,0,128,0));seen.add((x,y))
    check(len(rows)==2048 and len(seen)>1024,'stripe')
    return rows,steps

def run(decks,methods):
    out=[]
    for name,u,v in decks:
        radial=(name=='radial')
        rows,steps=riskgrid()if radial else stripe(u,v)
        raw=facet.sp.pack(rows)
        candidates={k:f(raw)for k,f in methods.items()}
        oracle=taylor.Original(rows)
        c={k:Counter()for k in methods}
        h=hashlib.sha256();marked=[]
        for a,b in facet.sp._build.Q:
            r=oracle.check(a,b,None);k=tuple(r['nearest'])
            p=a*u+b*v
            if radial and a==3*b:
                neg=(b>0 or b in (-1,-3))
                check(k[0]==(32768 if neg else 0),'radial identity')
            if not radial:
                check((k[0]&32768)==int(p>0)*32768,'affine sign')
            results={}
            for label,m in candidates.items():
                z=facet_read.ask(m,a,b)
                study.testcaps(m,a,b,z)
                w=z['words']
                check(z['decision']=='YES' and taylor.probed(w,r['box'],taylor.DIGITS)[1]<=0,'accurate')
                bad=sum(1<<i for i,(x,y)in enumerate(zip(k,w,strict=True))if x!=y)
                check(not bad&~z['uncertain'],'silent')
                c[label].update(calls=1,price=z['credits'],numeric=int(numeric(w)!=numeric(k)),
                    sign=int(w!=k and numeric(w)==numeric(k)),proved=int(not z['uncertain']))
                results[label]=[words(w),z['uncertain'],z['credits']]
            row=[a,b,words(k),results]
            if radial and a==3*b:marked.append(row)
            h.update((study.compact(row)+'\n').encode())
        for label,z in c.items():
            m=candidates[label]
            z['setup']=m.setup;z['setup_reads']=m.reads
            z['total']=m.setup+z['price']+facet.hy.live.STARTUP
        out.append(dict(name=name,sites=len(set(x[:2] for x in rows)),steps=steps,raw=facet.sha(raw),
                 packets={k:facet.sha(m.packet)for k,m in candidates.items()},ledger=h.hexdigest(),
                 events={k:m.details['events']for k,m in candidates.items()},counts=c,marked=marked))
    return out
DECKS=(('radial',3,1),('horizontal',1,0),('vertical',0,1),('diagonal',1,-1))
if __name__=='__main__':
    methods={'Wide':wide.make,'Horner':facet_horner.prepare,'PairedSign':paired_sign.prepare}
    if sys.argv[1:]==['--line']:
        import line
        methods['Line']=line.prepare
    else:check(len(sys.argv)==1,'argument')
    print(json.dumps(run(DECKS,methods),sort_keys=True,indent=2))

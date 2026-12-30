"""A constructed dense challenge with analytic signs. Development data only."""
from pathlib import Path
import sys,json,hashlib
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import facet,facet_read,wide,facet_horner,study
from facet import check,sp
from study import taylor,words,numeric
def factors(n):
    p=[1];steps=[]
    for _ in range(n):
        def mul(j):
            return [x-y for x,y in zip(p+[0]*j,[0]*j+p)]
        _,j,p=min((sum(map(abs,r)),j,r) for j in range(1,33)for r in [mul(j)])
        steps.append(j)
    check(sum(p)==0 and len(p)==sum(steps)+1,'product')
    return p,steps
def plant(n,mid=False,skew=6):
    p,steps=factors(n)
    counts=[]
    for x in p:
        k=0
        if mid:
            while (257*k+x)%4 or abs(257*k+x)>508*k:k+=1
        else:
            k=(abs(x)+126)//127
        counts.append(k)
    spent=sum(counts)
    block=4 if mid else 1
    check(spent<=2048 and (2048-spent)%block==0,'row budget')
    for i in range((2048-spent)//block):
        counts[i%len(p)]+=block
    rows=[]
    for ix,(x,c)in enumerate(zip(p,counts,strict=True)):
        if not c:continue
        s=ix-len(p)//2
        eligible=[(a,s-skew*a)for a in range(-128,129)if abs(s-skew*a)<=128]
        check(c<=len(eligible),'distinct sites')
        offset=(35*ix+7)%len(eligible)
        v=(257*c+x)//4 if mid else x
        lo,r=divmod(v,c)
        for j in range(c):
            a,b=eligible[(offset+j)%len(eligible)]
            tick=lo+(j<r)
            rows.append((a,b,tick,-tick,128,0))
    check(len(rows)==len(set(r[:2]for r in rows))==2048,'support')
    return rows,dict(order=n,midpoint=mid,degree=sum(steps),steps=steps,minimum=spent,skew=skew)
def trial(n,mid,skew):
    rows,details=plant(n,mid,skew)
    raw=sp.pack(rows)
    orig=facet.hy.live.prepare_wire(raw,sp)
    tests={'Checked':orig,'Wide':wide.make(raw),'Horner':facet_horner.prepare(raw)}
    ref=taylor.Original(rows)
    c={k:Counter()for k in tests}
    h=hashlib.sha256()
    marked=[]
    for a,b in sp._build.Q:
        r=ref.check(a,b,None)
        k=tuple(r['nearest'])
        if a==skew*b:
            # Numerator is a positive monomial times the exact product.
            # For positive b every factor is negative. For negative b all are positive.
            sign=-1 if b>0 and n%2 else 1
            p=0x3f01 if mid and sign>0 else 0x3f00 if mid else 0x8000 if sign<0 else 0
            check(k==(p,p^32768,0x3f80,0),'predicted word')
        results={}
        for method,t in tests.items():
            if method=='Checked':
                z=facet.hy.checked(t,a,b)
            else:
                z=facet_read.ask(t,a,b)
                study.testcaps(t,a,b,z)
            w=tuple(z['words'])
            check(z['decision']=='YES'and taylor.probed(w,r['box'],taylor.DIGITS)[1]<=0,'answer')
            bad=sum(1<<i for i,(x,y)in enumerate(zip(k,w,strict=True))if x!=y)
            check(not bad&~z['uncertain'],'silent')
            c[method].update(price=z['credits'],calls=1,miss=int(numeric(w)!=numeric(k)),
                             sign=int(w!=k and numeric(w)==numeric(k)),proved=int(not z['uncertain']))
            results[method]=[words(w),z['uncertain'],z['credits']]
        row=[a,b,words(k),results]
        if a==skew*b:marked.append(row)
        h.update((study.compact(row)+'\n').encode())
    meta=facet.hy.live.describe(orig,sp)
    for key,t in tests.items():
        d=c[key]
        d['setup']=meta['setup'] if key=='Checked'else t.setup
        d['setup_reads']=meta['raw_reads']+meta['public_reads'] if key=='Checked'else t.reads
        d['total']=d['price']+d['setup']+facet.hy.live.STARTUP
    return dict(**details,raw=facet.sha(raw),data=h.hexdigest(),packets={k:facet.sha(t.packet)for k,t in tests.items()},
         marked=marked,summary=c,events={k:t.details['events']for k,t in tests.items()if k!='Checked'})
def main():
    return [trial(d,d<70,6)for d in (59,60,83,84)]
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))

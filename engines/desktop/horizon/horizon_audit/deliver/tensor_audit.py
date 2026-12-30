"""Independent follow-up. Keep the original audit.py comparison untouched."""
import sys,math,json,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit as a
PIN='7b1f74223f677b7cffe2fd8676c98fa68de7dcc5813c301a020e8bf8fa826110'
a.check(a.sha((a.ROOT/'horizon10/tensor.py').read_bytes())==PIN,'tensor source')
import tensor as t
RAYS={(u,v)for u in range(17) for v in range(-16,17)
    if math.gcd(u,v)==1 and abs(u)+abs(v)<=16 and (u>0 or v>0)}
def form_oracle(data,bound=32):
    # Homogeneous moments recalculated independently by direct powers.
    for d in range(1,bound+1):
        coeffs=[math.comb(d,j)*sum(x**(d-j)*y**j*r for x,y,r in data)
            for j in range(d+1)]
        if any(coeffs):
            roots={q for q in RAYS if sum(v*q[0]**(d-j)*q[1]**j for j,v in enumerate(coeffs))==0}
            return coeffs,roots
    return [],set()
def orientation(swap):
    def key(s):return (s//3,s%3) if swap else (s%3,s//3)
    return [(*key(15*x+y),v,-v,v,-v)for x,y,v,*_ in a.CONTROL['rows'](-378)]
def canonical(ss):
    return tuple(sorted((x,y,r)for x,y,r in ss if r))
def verify_form(ss):
    # Only the data fed into form and roots count here. Research-side arithmetic is independent.
    m=t.Meter(10**8)
    found=t.form(m,ss)
    roots=t.roots(m,found)
    expected,ref=form_oracle(ss)
    a.check(found==expected and len(roots)==len(ref) and set(roots)==ref,'homogeneous coefficient or orientation')
    return dict(degree=len(found)-1 if found else None,roots=sorted(ref),fee=m.credits,width=m.width,mul=m.mul_width)
def direct_sites(s):
    data=tuple(a.compact.decode(s.packet))
    for j in range(4):
        if s.fixed&(1<<j):continue
        total=sum(v[j+1]for _,_,v in data)
        # |mean| lies on a midpoint iff its normalized odd numerator has exactly nine bits.
        if total and (abs(total)//(abs(total)&-abs(total))).bit_length()!=9:continue
        ss=canonical((x,y,(v[j+1]<<11)-v[0]*total) for x,y,v in data)
        yield j,ss
def algebra():
    # Powers 1 through 33 including degree 32 itself. The last is an intentional degree miss.
    out=[]
    for n in range(1,34):
        p=[(k-19,20-2*k,(-1)**k*math.comb(n,k))for k in range(n+1)]
        z=verify_form(p)
        a.check(z['degree']==(n if n<=32 else None),'limit')
        out.append(z)
    # A cheaper-to-reach coefficient at larger total degree is replaced by a later lower one.
    p=[(0,i,(-1)**i*math.comb(7,i))for i in range(8)]
    p.extend((i,0,(-1)**i*math.comb(3,i))for i in range(4))
    z=verify_form(p)
    a.check(z['degree']==3 and z['roots']==[(0,1)],'reset')
    return dict(sweep=out,reset=z)
def main():
    base=json.loads(Path(__file__).with_name('receipt.json').read_bytes())
    idx={v['id']:v for v in base['study']['records']}
    rows=list(a.cases())
    rows.extend([('wide_y',orientation(False),[(1,3),(-1,-3)]),
        ('narrow_y',orientation(True),[(3,1),(-3,-1)])])
    study=[]
    memo={}
    totals=collections.Counter()
    negs=collections.Counter()
    projections={}
    for name,wire,qs in rows:
        s=a.compact.make(a.wire(wire))
        if name in idx:a.check(idx[name]['wire']==s.raw,'changed input')
        ev=t.add(s)
        a.compactness(wire,ev.seal)
        a.check(ev.fee<=1400000 and ev.mult<=511 and ev.width<=1023,'setup')
        forms={}
        for j,ss in direct_sites(s):
            if ss not in memo:memo[ss]=verify_form(ss)
            forms[j]=memo[ss]
        for j,m,u,v,k in ev.proofs:
            a.check((u,v)in forms[j]['roots'],'emitted root')
        record=dict(id=name,wire=s.raw,forms=forms,proofs=ev.proofs,fee=ev.fee,state=ev.status,
            width=ev.width,mul=ev.mult,public_reads=ev.public_reads,bytes=ev.seal.used,queries=[])
        for i,q in enumerate(qs):
            bins=a.groups(wire,q)
            k,b,d=a.physical(bins)
            y=a.decision(k,b,d)
            if name in idx:
                original=idx[name]['queries'][i]
                a.check(tuple(original['query'])==q and a.brief(k)==original['nearest'] and y==original['feasibility'],'old oracle')
                n=totals
            else:
                pin=a.sha(json.dumps(bins,sort_keys=True).encode())
                a.check(projections.setdefault(i,pin)==pin,'changed projection')
                n=negs
            lift=a.reach.ask(s,*q)
            z=a.repair.ask(ev.seal,*q)
            a.account(s,bins,q,'Lift',lift)
            a.extra(ev.seal,q,lift,z)
            a.trace(bins,z,b,d)
            w=z['words']
            n[y]+=1
            n['unknown']+=bool(z['uncertain'])
            a.check(z['decision']==y and z['credits']<=24576,'decision')
            if w:
                mask=sum(1<<j for j,v in enumerate(w)if k[j]!=v)
                a.check(a.decision(w,b,d)=='YES' and not(mask&~z['uncertain']),'word claim')
                n['wrong']+=w!=k
            a.check(a.repair.ask(ev.seal,*q,z['credits'])==z,'exact replay')
            for h in (0,z['credits']-1):
                r=a.repair.ask(ev.seal,*q,h)
                a.check(r['denied']and r['decision']=='HOLD' and not r['words'] and not r['stages'] and not r['fixes'],'partial')
                n['denials']+=1
            record['queries'].append(dict(q=q,decision=y,nearest=a.brief(k),actual=a.brief(w),mask=z['uncertain'],fee=z['credits']))
        study.append(record)
    a.check(study[-2]['state']=='spent' and len(study[-2]['proofs'])==2 and
            study[-1]['state']=='ready' and len(study[-1]['proofs'])==4,'direction cost reversal')
    a.check(totals['wrong']==0 and totals['unknown']==0 and negs['wrong']==1,'comparison')
    print(json.dumps(dict(tensor=PIN,baseline=a.sha(Path(__file__).with_name('receipt.json').read_bytes()),
          prior_cases=totals,additional=negs,forms_checked=len(memo),orientation_projections=projections,records=study,
          abstract=algebra()),sort_keys=True,indent=2))
if __name__=='__main__':main()

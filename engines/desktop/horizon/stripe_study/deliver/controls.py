"""Small synthetic qualification, including hard failure, declined contacts and replay binding."""
from pathlib import Path
from itertools import product
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import stripe
from stripe_inputs import need,samples
from online import charge
from certify import prior_cost
from duplex import fixtures
c=stripe.c

def crowded():
    # Four distinct annihilating directions in four channels. Existing 16 proofs stay.
    rows=[]
    offsets=((1,0),(0,1),(2,3),(4,-5))
    for ds in product((0,1),repeat=4):
        x,y=[sum(d*r for d,r in zip(ds,p))for p in zip(*offsets)]
        z=(-1)**sum(ds)
        rows.extend([(x,y,z,-z,z,-z)]*128)
    need(len({v[:2]for v in rows})==16,'independent offsets')
    return c.ck.old.pack(rows)

def binding(engine):
    r,_,_=c.BANKS[engine]
    _,_,rows,q,_,_=list(fixtures())[7]
    raw=c.ck.old.pack(rows)
    obj=r.make(raw,1);z,detail=stripe.prepare(obj,engine)
    s=z.state;pin=stripe.receipt(z)
    result=stripe.response(z,*q)
    args=[raw,1,s.packet,pin,*q,stripe.CAP,result]
    need(stripe.verify(*args,engine)==result,'positive binding')
    # Each variation is in memory. Never mutate the saved packet or wire.
    d=c.data_end(s.packet)
    need(d<s.used,'extension')
    altered=bytearray(s.packet);altered[d+1]^=1
    rejected=[]
    edits=[('wire',0,c.ck.old.pack(rows[1:]+rows[:1])),('horizon',1,2),('extension',2,bytes(altered)),
           ('receipt',3,dict(pin,version='changed')),('query',4,-q[0]),('cap',6,24575),
           ('result',7,dict(result,uncertain=255))]
    for label,i,v in edits:
        a=args.copy();a[i]=v
        try:stripe.verify(*a,engine)
        except ValueError:rejected.append(label)
        else:raise ArithmeticError('accepted '+label)
    # The small-cap adapter never issues a partial word.
    b=r.ask(obj,*q)['credits']
    checks=0
    for cap in range(b,result['credits']+1):
        v=stripe.ask(z,*q,cap);charge(v,cap)
        if cap<result['credits']:need(v['decision']=='HOLD'and v['denied']and not v['words']and not v['stripe'],'cut')
        else:need(v['decision']==result['decision']and v['words']==result['words'],'exact')
        checks+=1
    need(checks>1,"cover extension debits")
    return dict(packet=pin['packet'],negative=rejected,supplement_caps=checks)

def limits(engine):
    r,_,_=c.BANKS[engine];report=[]
    for name,w,qs in samples():
        if name not in ('sky18','sky19'):continue
        obj=r.make(w,len(qs));s=obj.state
        t,b=c.make_relation(s,engine,c.LIMIT-prior_cost(obj))
        exact,e=c.make_relation(s,engine,b['fee'])
        need(exact==t and b==e and b['status']=='ready','last credit')
        for v in (0,b['fee']//2,b['fee']-1):
            original,z=c.make_relation(s,engine,v)
            need(z['status']=='setup limit'and z['denied']and z['fee']<=v and original==s,'setup preservation')
            report.append([name,v,z['fee'],z['denied']])
    for label,raw,status in [('full',crowded(),'no room'),('constant',c.ck.old.pack([(0,0,0,1,2,3)]*2048),'fixed')]:
        obj=r.make(raw,1)
        z,b=stripe.prepare(obj,engine)
        need(b['status']==status and z.state==obj.state,('preserve',label,b))
        u=r.ask(obj,1,1);v=stripe.ask(z,1,1)
        need(u['decision']==v['decision']and u['words']==v['words']and not v['stripe'],'not applicable')
        report.append([label,b['old_bytes'],b['status'],b['fee']])
    return report

def focused():
    # Isolated post-stage controls, not a claim that an upstream stage chose them.
    peak=checks=0
    for f in (105,348,816):
        m=c.shore.Meter(stripe.HEADROOM)
        sides={b:(1,tuple((k,1 if not k&1 else -1)for k in range(1,31)))for b in (-1,1)}
        table={i:(-511 if i&1 else 511,9,sides)for i in range(4)}
        centers=tuple(t[0]<<(f+124)for t in table.values())
        w=(0,)*4
        out,risk,proof=stripe.correction(m.op,(False,table),15,1,f,centers,w,15)
        need(not risk and len(proof)==4 and out==(0x3f80,0xbf7f,0x3f80,0xbf7f),'normal parity')
        peak=max(peak,m.credits);checks+=1
        for reason in ('off_axis','other_anchor','unknown'):
            n=c.shore.Meter(stripe.HEADROOM)
            if reason=='off_axis':q=(14,2);ct=centers;tab=table
            elif reason=='other_anchor':q=(15,1);ct=tuple(v+2 for v in centers);tab=table
            else:q=(15,1);ct=centers;tab={i:(odd,e,{1:(c.UNKNOWN,())})for i,(odd,e,_)in table.items()}
            need(stripe.correction(n.op,(False,tab),*q,f,ct,w,15)==(w,15,()),reason)
            checks+=1
    return dict(checks=checks,peak=peak)
def main():
    return dict(kernel=focused(),engines={e:dict(limits=limits(e),binding=binding(e))for e in c.BANKS})
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))

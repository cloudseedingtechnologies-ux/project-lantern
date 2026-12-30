"""New synthetic post-draw controls. Preserve the projected measure while splitting sites."""
from pathlib import Path
import sys,json
from collections import Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import stripe
from stripe_inputs import samples,physical,sha,dump,need
import stripe_oracle as oracle
from online import charge
from certify import check_setup,cross
def sources():
    for name,raw,_ in samples():
        rows=physical(raw)
        hist=Counter(z[:2]for z in rows)
        dim=[len({t[j]for t in rows}) for j in range(2)]
        if len(hist)!=512 or set(hist.values())!={4} or min(dim)!=4:continue
        yield name,raw,[(x,y,*v)if dim[0]==4 else (y,x,*v)for x,y,*v in rows]
def fixtures():
    for name,wire,original in sources():
        for a,b in ((15,1),(-15,1),(15,-1),(-15,-1)):
            for flip,tie in ((False,False),(True,False),(False,True)):
                rows=[];seen=Counter()
                for x,y,*v in original:
                    j=seen[x,y];seen[x,y]+=1
                    d=1 if x!=128 else -1
                    if j<2 and abs(y-a*b*d)<=128:
                        x,y=x+d,y-a*b*d
                    if tie:v[0]=64+(j==3)
                    rows.append((y,x,*[-t for t in v])if flip else(x,y,*v))
                q=(b,a)if flip else(a,b)
                p=oracle.project(original,(a,b))
                p2=oracle.project(rows,q)
                need(p.keys()==p2.keys(),'projected support')
                for score,z in p.items():
                    candidate=[z[0],*([-h for h in z[1:]]if flip else z[1:])]
                    if tie:candidate[1]=257
                    need(candidate==p2[score],'split coefficients')
                yield name,wire,rows,q,tie,flip

def main():
    report=[];totals={k:Counter()for k in stripe.c.BANKS}
    for name,w,rows,(a,b),tie,flip in fixtures():
        wire=stripe.c.ck.old.pack(rows)
        t=oracle.truth(rows,(a,b))
        need(t['gate']=='YES','control')
        if tie:need(t['contacts'][0]=='tie' and t['words'][0]&1==0,'ties to even')
        line=dict(source=sha(w),wire=sha(wire),q=[a,b],tie=tie,flip=flip,reference=t)
        for key,(r,_,_)in stripe.c.BANKS.items():
            base=r.make(wire,1);obj,setup=check_setup(r,key,base,wire)
            need(setup['within_residual'],'extra allowance')
            raw=r.ask(base,a,b);new=stripe.ask(obj,a,b);charge(new,stripe.CAP)
            need(t['gate']==new['decision']==raw['decision'],'decision')
            need(tuple(new['words'])==t['words']and not new['uncertain'],'nearest')
            c=totals[key]
            c['calls']+=1;c['old_risk']+=bool(raw['uncertain']);c['stripe_calls']+=bool(new['stripe'])
            c['old_mismatch']+=tuple(raw['words'])!=t['words']
            c['fixed_lanes']+=len(new['stripe'])
            c['changed_magnitudes']+=sum((u&32767)!=(v&32767)for u,v in zip(raw['words'],new['words']))
            c['exact_ties']+=sum(k=='tie'for k in t['contacts'])
            c['extra']+=new['stripe_fee'];c['peak']=max(c['peak'],new['stripe_fee'])
            for cap in (new['credits']-1,new['credits']):
                q=stripe.ask(obj,a,b,cap)
                charge(q,cap)
                if cap<new['credits']:need(q['denied'] and not q['words']and not q['stripe'],'denied')
                else:need(q==new,'exact fee')
            line[key]=dict(sites=obj.state.n,packet=sha(obj.state.packet),relation=setup['receipt']['bytes'],
                        setup=setup['receipt']['fee'],reads=setup['receipt']['public_reads'],
                        first=raw['words'],decision=new['decision'],after=new['words'],uncertain=raw['uncertain'],
                        resolved=new['stripe'],low=raw['credits'],high=new['credits'],plan=new['plan'])
        report.append(line)
    need(len(report)==12,'controls')
    return dict(summary=totals,rows=report)
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))

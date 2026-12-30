"""Adversarial synthetic controls. Generated after the primary numerical code was set."""
from pathlib import Path
from math import comb
from collections import Counter
import sys,hashlib,json,itertools
sys.path.insert(0,str(Path(__file__).resolve().parent))
import study,facet,facet_read
from study import check,words,numeric,taylor
from facet import sp,hy

def dense(diagonal=False,swap=False):
    # Every x gets eight distinct y. At a horizontal query the first two
    # coordinates are exact opposite BF16 midpoints. The third is zero.
    for ix in range(256):
        x=ix-128
        for t in range(8):
            y=((ix*35+t*29)%256)-128
            p=64+(t in (0,1))
            w=(3*t-10)+(t==0)*-4
            keys=(y,x) if swap else(x,y)
            yield (*keys,p,-p,w,127 if t!=6 else -128)

def tiny(step,diag=False,power=13):
    # First lane polynomial step*(1-T)^power. The other lanes include
    # two exact zeros, one global and one exact at each projection.
    rows=[]
    for k in range(power+1):
        v=step*(-1)**k*comb(power,k)
        while v:
            h=max(-128,min(127,v));v-=h
            x=k-power//2
            rows.append((x,x if diag else 0,h,0,0,0))
    check(len(rows)<2048,'length')
    rows.extend([(0,0,0,0,0,0)]*(2048-len(rows)))
    return rows
def decks():
    yield 'zero',[(i%257-128,i//257,0,0,0,0)for i in range(2048)]
    yield 'unit',[(i%257-128,i//257,128,-128,1,-1)for i in range(2048)]
    yield 'tie',[(i//4%257-128,i//1028,64+(i%4==0),-64-(i%4==0),1,0) for i in range(2048)]
    yield 'dense-x',list(dense())
    yield 'dense-y',list(dense(swap=True))
    yield 'single-axis',tiny(4)
    yield 'diagonal',tiny(4,True)
    yield 'small',tiny(1)
    yield 'overlap',tiny(2,True)
    yield 'odd-negative',tiny(-7,True)

def altered(data,offset):
    return data[:offset]+bytes([data[offset]^1])+data[offset+1:]
def reject(raw,p,c):
    try:facet.receive(raw,p,c)
    except ValueError:return 1
    raise AssertionError('accepted mismatched transport')
def encode_test():
    m=facet.Meter(200000,sp.initialize())
    seen=set()
    for a in range(16):
        for b in range(16):
            if a&b:continue
            tag=facet.encode(a,b)
            check(tag not in seen and not 16<=tag<=61 and tag!=255,'wire code')
            check(facet.decode(tag,m.op)==(a,b),'tag')
            seen.add(tag)
    check(len(seen)==81,'states')
    return len(seen)
def run(factory=facet.prepare):
    h=hashlib.sha256();results=[]
    for n,rows in decks():
        raw=sp.pack(rows)
        test=factory(raw)
        prior=hy.live.prepare_wire(raw,sp)
        rr=taylor.Original(rows)
        c=Counter()
        peak=Counter()
        damage=0
        if factory is facet.prepare and n in ('dense-y','diagonal'):
            cert=facet.pin(test)
            check(facet.receive(raw,test.packet,cert)==test,'exact receiver')
            damage+=reject(altered(raw,2),test.packet,cert)
            damage+=reject(raw,altered(test.packet,7),cert)
            damage+=reject(raw,altered(test.packet,6400),cert)
            damage+=reject(raw,test.packet,dict(cert,packet='0'*64))
        for a,b in sp._build.Q:
            z=facet_read.ask(test,a,b)
            study.testcaps(test,a,b,z)
            w=z['words'];u=z['decision']
            x=rr.check(a,b,w)
            k=tuple(x['nearest'])
            old=hy.checked(prior,a,b)
            if old['words']:
                check(taylor.probed(old['words'],x['box'],taylor.DIGITS)[1]<=0 or
                      (x['threshold_identity'] and numeric(k)==numeric(old['words'])),'old actual')
            bad=sum(1<<j for j,(u0,v0)in enumerate(zip(k,w))if u0!=v0)
            check(not bad&~z['uncertain'],'nearest')
            check(u=='HOLD'or (u=='YES')==(x['feasible']=='POSSIBLE'),'exclusion')
            c.update(yes=int(u=='YES'),no=int(u=='IMPOSSIBLE'),hold=int(u=='HOLD'),
                costs=z['credits'],base=old['credits'],proved=int(bool(w)and not z['uncertain']),
                old_proved=int(bool(old['words'])and not old['uncertain']),
                miss=bool(bad),old_miss=bool(old['words'] and tuple(old['words'])!=k),
                old_lost=int(bool(old['words']) and not w),new_gained=int(not old['words'] and bool(w)),
                exact_zero=x['zeros'].bit_count(),ties=x['ties'].bit_count())
            c[z['route']]+=1
            for k0 in ('mult','width','credits','visits'):peak[k0]=max(peak[k0],z[k0])
            h.update((study.compact([n,a,b,x['feasible'],k,u,w,z['uncertain'],z['credits']])+'\n').encode())
        check(c['yes']+c['no']+c['hold']==544,'count')
        check(not c['old_lost'] and not c['hold'],'refusal')
        results.append(dict(name=n,raw=study.sha(raw),packet=study.sha(test.packet),rejected=damage,
                           peak=peak,totals=c,details=test.details))
    return dict(cells=encode_test(),results=results,ledger=h.hexdigest())
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))

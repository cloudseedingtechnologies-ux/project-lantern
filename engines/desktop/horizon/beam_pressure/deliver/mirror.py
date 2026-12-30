"""Read-only Horizon13 stress run against the prior frozen synthetic controls."""
from pathlib import Path
import sys, json, hashlib
from collections import Counter
R=Path(__file__).resolve().parents[2]
PINS={
 'horizon13/reader13.py':'e70fa91ce8eed7b89a2d0031a33f158392b767e997b3f195710efa04f57cf4d2',
 'horizon13/beam.py':'b26d1589adbcd69ec1e19d9899bb09d4b45592426e0aec2550678fe7c7dbb612',
 'rapid_audit/deliver/SHA256SUMS':'30b8b937216f09c135b9078e2ae7f8f675e5ae2c3e708f3ac093cc6b5aaa16cd',
}
def digest(z):return hashlib.sha256(z).hexdigest()
def check(t,v):
    if not t:raise ArithmeticError(v)
for f,k in PINS.items():check(digest((R/f).read_bytes())==k,'pin '+f)
A=R/'rapid_audit'/'deliver'
for line in (A/'SHA256SUMS').read_text().splitlines():
    h,f=line.split()
    check(digest((A/f).read_bytes())==h,'control '+f)
sys.path[:0]=[str(R/'horizon13'),str(A)]
import reader13 as r
import boundary as oldb
import calls as controls
from audit import spec,quote,data,x,sc,update
beam=r.beam;CAP=r.CAP

def plan(n,p,count):
    # Independent direct-expression decision with k live value columns.
    k=count-1
    hi=7*n+(3+6*k)*p+3478+578*k
    two=hi+900+(7+3*k)*p
    med=7*n+(7+3*k)*p+1250
    low=7*n+14*p+1100
    for f,c,t in [((105,816),1,two+20*p),((105,816),0,two),((816,),0,hi),((348,),0,med),((105,),0,low)]:
        if t<=CAP:return f,bool(c),t
    raise ArithmeticError('unreachable')

def single(obj,a,b,cuts=False):
    t=r.response(obj,a,b)
    fr=dict(binding=r.receipt(obj),query=[a,b],cap=CAP,**r.ask(obj,a,b,CAP,True))
    check(data(t)==data(fr),('rapid',a,b,t,fr))
    q=t['credits']
    check(quote(t['units'])==q and 0<q<=CAP and t['denied'] is None,'tariff')
    check(t['mult']<=511 and t['width']<=1023,'width')
    if obj.route=='Beam':
        check(q<=t['reserve']<=CAP,'budget')
        if not t['direct']:
            n=obj.state.n;p=t['bins'];k=1+sum(bool(v)for v in obj.state.counts)
            f,c,base=plan(n,p,k)
            check((f,c)==(t['plan'],t['can_prove']),'plan')
            check(t['reserve'] in (base,min(CAP,base+600),CAP),'reserve')
            check(q-t['extra']<=base or t['reserve']==CAP,'base debit')
    caps=range(q+1)if cuts else sorted({0,q//2,q-1,q,min(q+1,CAP)})
    h=hashlib.sha256();deny=Counter()
    for cap in caps:
        ref=r.ask(obj,a,b,cap,False);fast=r.ask(obj,a,b,cap,True)
        check(data(ref)==data(fast),'undercut')
        check(ref['credits']==quote(ref['units'])<=cap,'partial payment')
        if cap<q:
            check(ref['denied'] and ref['decision']=='HOLD' and not ref['words']and not ref.get('stages'),'denial')
            deny[ref['denied']]+=1
        else:check(data(dict(binding=r.receipt(obj),query=[a,b],cap=CAP,**ref))==data(t),'exact cost replay')
        update(h,ref)
    return t,len(caps),deny,h.hexdigest()

def all_inputs():
    yield from controls.cases()
    for order in (32,31):
        for side in (-1,1):
            yield 'prior_%d_%d'%(order,side),oldb.wire(order,side),[(15,1)]

def main():
    h=hashlib.sha256();trans=Counter();prices=Counter();peaks=Counter()
    ns=Counter();deny=Counter();corrections=[];grams=Counter();streams=[]
    prior={it['name']:it for it in json.loads((A/'calls.json').read_text())['streams']}
    old={it['wire']:it for it in json.loads((A/'boundary.json').read_text())}
    for name,rows,qs in all_inputs():
        data0=spec.old.pack(rows);obj=r.make(data0,len(qs));legacy=x.make(data0,len(qs))
        raw=digest(data0);packet=digest(obj.state.packet)
        check(legacy.state.packet==obj.state.packet and legacy.setup==obj.setup and legacy.reads==obj.reads,'state')
        if name in prior:check(raw==prior[name]['wire'] and packet==prior[name]['packet']and len(qs)==prior[name]['addresses'],'prior wire')
        else:check(raw in old,'legacy boundary')
        st=Counter();stages=Counter();price=Counter()
        for i,(a,b) in enumerate(qs):
            full=i==0 and name in ('fixed','sites14','four16','tiny4')
            t,c,d,sub=single(obj,a,b,full)
            u=x.response(legacy,a,b)
            if name.startswith('prior_'):check(data(u)==data(old[raw]['original']),'legacy evidence')
            update(h,(t,sub))
            ns['caps']+=c;ns['full']+=1
            deny.update(d)
            trans[u['decision']+'->'+t['decision']]+=1
            if t['decision']==u['decision']=='YES':
                ns['paired_yes']+=1;ns['same_words']+=t['words']==u['words']
                ns['old_uncertain']+=bool(u['uncertain']);ns['new_uncertain']+=bool(t['uncertain'])
                if t['words']!=u['words'] or (not u['uncertain']and t['uncertain']):
                    corrections.append(dict(name=name,index=i,query=[a,b],before=u['words'],after=t['words'],
                                 uncertain=[u['uncertain'],t['uncertain']]))
            k='->'.join(map(str,t.get('plan',())))or ('direct' if t.get('direct')else 'dense')
            grams[k]+=1
            st[t['decision']]+=1
            if k not in ('direct','dense'):
                for s in t['stages']:stages[str(s[0])+'_'+s[6]]+=1
                ns['fixes']+=len(t['fixes']);ns['exact']+=len(t['exact']);ns['deferred']+=t['deferred']
            price['prior']+=u['credits'];price['now']+=t['credits']
            for key in ('gate','width','mult','credits','loads','public_reads','reserve','blocks','extra'):
                peaks[key]=max(peaks[key],t.get(key,0))
        prices.update(price)
        streams.append(dict(name=name,batch=len(qs),wire=raw,packet=packet,setup=obj.setup,reads=obj.reads,
                          route=obj.route,stages=stages,outcomes=st,prices=price))
    check(ns['full']==1906,'coverage')
    return dict(trace=h.hexdigest(),streams=streams,transitions=trans,changes=corrections,
                plans=grams,counts=ns,denials=deny,prices=prices,maximum=peaks,inputs=PINS)
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))

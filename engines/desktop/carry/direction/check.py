"""Charge reconstruction and binding checks against a separately certified prior."""
from collections import Counter
from pathlib import Path
from runpy import run_path
import copy
A=run_path(str(Path(__file__).resolve().parents[1]/'direction_audit/verify.py'))
need=A['need']
O=run_path(str(Path(__file__).resolve().parents[1]/'direction_audit/orthogonal.py'))
def crosscheck(q,z,proposal):
    # Independent instruction counts. The independent second-order verifier
    # uses the explicit vector identity and interval. Here we check the trace.
    C=Counter(Add=1,LShift=1)
    K=[]
    for word in proposal:
        C.update(BitAnd=1,Compare=1)
        if word%32768>=128:return ('magnitude',),C
        C.update(Compare=1,USub=int(word>=32768))
        K.append((-1 if word>=32768 else 1)*(word%32768))
    C.update(LShift=2,Sub=4)
    d=z['d'];s=z['s'];F=z['F'];e=z['e'];A=z['A']
    for u,k in zip(d,K,strict=True):
        C.update(Compare=1,Mult=2)
        if u*K[s]!=k*d[s]:return ('alignment',),C
        C.update(Compare=1,abs=1,LShift=1,Mult=1,Sub=1)
        if abs(u*A-k*2**F)+2**(F-e-1)>2**(F-1):return ('cell',),C
    C.update(LShift=3,abs=1,Sub=2,Add=2,Mult=7,Compare=1)
    h=abs(99*A*d[s]-100*K[s]*2**F)
    radius=198*d[s]
    top=(h+radius)**2+9801*4**(F-e)
    b=100*K[s]**2*4**F
    if top<=b:return ('upper',h,radius,top,b),C
    C.update(Sub=1,max=1,Mult=1,Compare=1)
    return ('both',h,radius,top,b,max(0,h-radius)**2),C

def transverse(z,proposal):
    C=Counter(Add=8,Mult=8)
    K=[]
    for word in proposal:
        C.update(BitAnd=1,Compare=1)
        if word%32768>=128:return ('magnitude',),C
        C.update(Compare=1,USub=int(word>=32768))
        K.append((-1 if word>=32768 else 1)*(word%32768))
    C.update(LShift=2,Sub=3)
    d=z['d'];s=z['s'];F=z['F'];A=z['A']
    for u,k in zip(d,K,strict=True):
        C.update(Compare=1,Mult=2)
        if u*K[s]!=k*d[s]:return ('alignment',),C
        C.update(Compare=1,abs=1,LShift=1,Mult=1,Sub=1)
        if abs(u*A-k*2**F)+2**(F-20)>2**(F-1):return ('cell',),C
    M=z['M'];m=z['m'];hi=lo=0
    for j in range(4):
        for i in range(j):
            v=abs(d[i]*M[j]-d[j]*M[i])
            w=2*(abs(d[i])+abs(d[j]))
            hi+=(v+w)**2
            lo+=max(v-w,0)**2
            C.update(Mult=4,abs=3,Sub=2,Add=4,max=1,LShift=1)
    C.update(LShift=3,abs=1,Sub=2,Mult=16,Add=2,Compare=1)
    h=abs(99*A*d[s]-100*K[s]*2**F)
    radius=198*d[s]
    r2=sum(y*y for y in d)**2
    fact=9801*d[s]**2*4**(F+126+z['p']-z['t'])
    top=(h+radius)**2*r2*(m-2)**2+fact*hi
    b=100*K[s]**2*4**F*r2
    if top<=b*(m-2)**2:return ('upper',h,radius,hi,top,b*(m-2)**2),C
    C.update(Sub=1,max=1,Mult=6,Add=2,Compare=1)
    return ('both',h,radius,hi,top,b*(m-2)**2,lo,max(0,h-radius)**2*r2*(m+2)**2+fact*lo,b*(m+2)**2),C
def receiver():
    return run_path(str(Path(__file__).resolve().parents[1]/'direction_audit/moments.py'))
def projected(z,proposal):
    C=Counter()
    K=[]
    for word in proposal:
        C.update(BitAnd=1,Compare=1)
        if word%32768>=128:return ('magnitude',),C
        C.update(Compare=1,USub=int(word>=32768))
        K.append((-1 if word>=32768 else 1)*(word%32768))
    C.update(LShift=2,Sub=3)
    d=z['d'];s=z['s'];F=z['F'];j=z['j'];A=z['A']
    for u,k in zip(d,K,strict=True):
        C.update(Compare=1,Mult=2)
        if u*K[s]!=k*d[s]:return ('alignment',),C
        C.update(Compare=1,abs=1,LShift=1,Mult=1,Sub=1)
        if abs(u*A-k*2**F)+2**(F-44)>2**(F-1):return ('cell',),C
        C.update(Add=1,Mult=1)
    C.update(LShift=2,abs=1,Sub=1,Add=3,Mult=12,Compare=1)
    h=abs(99*A*d[s]-100*K[s]*2**F)
    radius=198*d[s]
    r=sum(y*y for y in d)
    fact=9801*d[s]**2*2**F
    top=(h+radius)**2*r+fact*(j+2)
    b=100*K[s]**2*4**F*r
    if top<=b:return ('upper',h,radius,top,b),C
    C.update(Sub=2,max=2,Mult=3,Add=1,Compare=1)
    return ('both',h,radius,top,b,max(0,h-radius)**2*r+fact*max(0,j-1)),C
def tariff(C):
    return sum(A['Q']['PRICE'][k]*n for k,n in C.items())
def raised(trace,c):
    old=copy.deepcopy(trace)
    old['cost']+=c
    if 'negative'in old:old['negative']['cost']+=c
    return old
def verify(rows,q,info,prior,now,verified=None):
    need(not prior['denied']and not now['denied']and not prior['opens'] and prior['attempts'] in (1,2),'precondition')
    C=Counter(prior['units']);added=Counter(Compare=1) # recognize packed header
    if q in info:
        added.update(Compare=5,abs=4,Add=6,Sub=2,Mult=4,FloorDiv=4,RShift=5,LShift=1)
    steps=[raised(prior['trace'][0],tariff(added))]
    if prior['attempts']==2:
        if q in info:added.update(BitAnd=4)
        steps.append(raised(prior['trace'][1],tariff(added)))
    C.update(added)
    neg=steps[-1].get('negative')
    reason=prior['reason'];words=prior['words'];out=prior['outcome']
    if q in info and out=='HOLD':
        need(len(steps)==2 and steps[1]['action']=='suffix','extension order')
        z=info[q];k=4-z['mask'].bit_count()
        C.update(Compare=2,Add=4,Sub=3,LShift=1,Mult=1,FloorDiv=1,BitAnd=1)
        if 'e' in z or 'j'in z or 'wedge'in z:
            proposal=steps[-1]['words']
            if 'wedge'in z:
                action='wedge'
                out,_=verified['vote'](q,info,proposal)
                proof,U=transverse(z,proposal)
            elif 'j'in z:
                action='moments'
                out,_=receiver()['vote'](q,info,proposal)
                proof,U=projected(z,proposal)
            else:
                action='orthogonal'
                out,_=O['vote'](q,info,proposal)
                proof,U=crosscheck(q,z,proposal)
            C.update(U)
            step=dict(action=action,alpha=z['A'],proof=proof,proposal=proposal,result=out,cost=tariff(C))
            neg=None if out=='YES'else dict(rule=action,impossible=out=='IMPOSSIBLE',cost=tariff(C))
            words=proposal if out=='YES'else()
            reason={'YES':action,'HOLD':'box','IMPOSSIBLE':'impossible'}[out]
        else:
            C.update(Add=k,Sub=k,LShift=4+k,Mult=k,BitAnd=4)
            box,proposal,ok,excluded,U=A['third'](rows,q,info)
            C.update(U)
            # The observer returns combined gate and exclusion counts. Recover
            # first-attempt cost with a separate evaluation of the gate alone.
            gate=A['G']['gate'](box)[2]
            step=dict(action='direction',scale=box[0][0],box=box,words=proposal,ok=ok,
                cost=tariff(C)-tariff(U)+tariff(gate),amplitude=z['A'])
            if ok:
                out='YES';reason='direction';words=proposal;neg=None
            else:
                out='IMPOSSIBLE'if excluded else'HOLD';reason='impossible'if excluded else'box'
                neg=dict(rule='relative_denominator_or_subnormal',nonzero=z['mask']!=15,impossible=excluded,cost=tariff(C))
                step['negative']=neg
        steps.append(step)
    expected=dict(status='YES'if words else'HOLD',outcome=out,words=words,reason=reason,
        trace=steps,negative=neg,visits=prior['visits'],opens=[],attempts=len(steps),rom_bytes=prior['rom_bytes'],
        denied=None,units=dict(C),credits=tariff(C))
    if expected!=now:
        keys=[x for x in expected if expected[x]!=now[x]]
        raise ValueError(('receipt disagreement',q,keys,tariff(C),now.get('credits'),
                         {k:(C[k],now['units'][k])for k in C if C[k]!=now['units'][k]}))
    need(len(steps)<=3 and len(set(now['visits']))==len(now['visits'])<=5 and tariff(C)<=24576,'caps')
    return True

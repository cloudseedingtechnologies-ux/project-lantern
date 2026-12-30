"""Independent ray dispatch, physical traffic and terminal certificate checks.

Trusted packet binding, selected labels and enclosure ROM are prerequisites.
The verifier imports no reader, sealer, generator or study module.
"""
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
from math import gcd
from collections import Counter

HERE=Path(__file__).resolve().parent
spec=spec_from_file_location('_ray_stride_auditor',HERE.parent/'stride_review/audit.py')
A=module_from_spec(spec)
spec.loader.exec_module(A)
G=A.G
Q=A.Q
TAGS=('Project','Relift','RayBank')
CAP=24576
need=A.need
charge=A.charge


def _span(n):
    # Ten physical slots for up to seven disjoint, equal-width bodies.
    return min(8,10//n)


def ceilings(t):
    need(t in TAGS,'policy')
    bank=t=='RayBank'
    d=48 if bank else 13
    # Each projected packet has one component. A raw list has at most
    # floor((512*span-47)/13) entries. Relifting only wins by reducing the
    # original quote on at most 257 points. The n=1 case dominates both.
    bound=32+429+20+249+d if bank else 35*311+208+6597+7
    return dict(identity_other=1+22597,identity_dense=d+18191,
                redirect=bound,
                max_records=15,max_dispatch=d)


def _table_index(q):
    a,b=q
    return 33*(a+16)+b+16


def multiplicity(i):
    a,b=G.DIRECTIONS[i]
    return 2*(16//(abs(a)+abs(b)))


class Front(A._prefix.Machine):
    def __init__(self,t,tree,buf,q,cap):
        super().__init__(A,t,tree,buf,q,cap)
        self.bank=t=='RayBank'
        self.redirect=None
        self.n=0
        self.hit=None

    def route(self):
        # The first physical record is already resident, including at cap zero.
        if not self.op('eq',self.tree[0],3):return
        n=self.n=self.tree[72]
        if not self.op('gt',n,0):return
        labels=tuple(self.tree[73:73+n])
        need(n<=7 and len(set(labels))==n and max(labels)<160,'ray labels')
        k=_table_index(self.q)
        ray=self.rom(A.O.RAY+k,1)
        need(ray==G.DINDEX[self.q],'direction ROM')
        cumulative=0
        for j,h in enumerate(labels):
            match=self.op('eq',ray,h)
            if self.bank:
                if match:
                    value=self.rom(50000+k,1)
                    expected=2*(gcd(self.a,self.b)-1)+int(self.a<0 or (self.a==0 and self.b<0))
                    need(value==expected and value<multiplicity(h),'bank local tick')
                    self.redirect=self.op('Add',cumulative,value)
                    need(0<=self.redirect<126,'bank slot')
                else:
                    m=self.rom(51089+h,1)
                    need(m==multiplicity(h),'bank counts')
                    cumulative=self.op('Add',cumulative,m)
            elif match:
                self.redirect=16+j*_span(n)
            if match:
                self.hit=j
                need(not (A.uint(self.tree,4,20)>>h)&1,'redirected global zero')
                return

    def body(self,virtual_count):
        # A virtual request always opens the entire 512-byte window,
        # including any shared mass bytes it overlaps.
        if self.redirect is None:
            data=self.tree
            if self.tree[0]==3:
                data=data[:72]+bytes(8)+data[80:]
            return data,list(range(1,virtual_count+1))
        need(not self.bank,'bank has no virtual packet')
        start=(self.redirect-1)*512
        n=A.uint(self.tree,start+2,2)
        need(32<n<=512*_span(self.n) and self.tree[start]==4,'body length')
        need(self.tree[start+4:start+24]==self.tree[4:24],'body directions')
        virtual=(self.tree[start:start+n]+self.tree[25*512:25*512+2610]).ljust(15872,b'\x00')
        length=virtual_count*512
        nb=(min(n,length)+511)//512
        nd=(min(2610,max(0,length-n))+511)//512
        slots=[1,*range(self.redirect,self.redirect+nb),*range(26,26+nd)]
        return virtual,slots

    def fields(self):
        word=A.uint(self.tree,7680+64*self.redirect,64)
        mask=(1<<100)-1
        sign=1<<99
        mass=word&mask
        m=tuple((((word>>(100*i))&mask)^sign)-sign for i in (1,2,3,4))
        shift=word>>500
        need(mass>0 and shift<=269,'bank entry')
        return mass,m,shift

    def bankbox(self):
        op=self.op
        d,z,p=self.fields()
        x=op('LShift',d,261)
        r=op('Add',op('LShift',1,261),2048*29)
        lo,hi=op('Sub',x,r),op('Add',x,r)
        lim=op('LShift',hi,7)
        e=op('Add',op('LShift',1,p),262144*29)
        out=[(lo,hi)]
        for v in z:
            n=op('LShift',v,p)
            l=op('max',op('USub',lim),op('Sub',n,e))
            h=op('min',lim,op('Add',n,e))
            out.append((l,h))
        return out

    def bank_sequence(self):
        box=self.bankbox()
        self.attempts+=1
        words,ok=self.gate(box)
        self.trace.append(dict(action='bank',words=words,ok=ok,cost=self.paid,box=box,scale=Q))
        if not ok and not self.tiny(box):self.strict(box,words)


def _bank_full(front,event):
    # Independent arithmetic, distinct from the order-sensitive prefix path.
    d,z,p=front.fields()
    half=(1<<261)+2048*29
    mass=(d*(1<<261)-half,d*(1<<261)+half)
    unit=1<<p
    bound=128*mass[1]
    rad=unit+262144*29
    box=[mass]+[(max(-bound,v*unit-rad),min(bound,v*unit+rad)) for v in z]
    r=object.__new__(A.Replay)
    r.C=Counter(front.count)
    r.C.update(LShift=8,Add=7,Sub=5,USub=4,min=4,max=4)
    r.peak=max(front.peak,max(abs(x).bit_length() for pair in box for x in pair))
    r.mult=0
    w,ok=r.gate(box)
    need(len(event['trace'])==event['attempts']==1,'bank attempts')
    trace=event['trace'][0]
    need(trace['action']=='bank' and trace['scale']==Q and list(map(tuple,trace['box']))==box,'bank enclosure')
    need(tuple(trace['words'])==w and trace['ok'] is ok and trace['cost']==charge(r.C),'bank gate')
    if ok:
        outcome,reason,neg='YES','bank',None
    else:
        tiny=r.tiny(box)
        bad=tiny or r.strict(box,w)
        outcome='IMPOSSIBLE' if bad else 'HOLD'
        reason=('tiny' if tiny else 'strict') if bad else 'box'
        neg=dict(nonzero=True,tiny=tiny,impossible=bad,cost=charge(r.C))
    need(event['status']==('YES' if ok else 'HOLD') and event['outcome']==outcome,'bank outcome')
    need(event['reason']==reason and event['negative']==neg and tuple(event['words'])==(w if ok else ()),'bank certificate')
    need(event['units']==dict(r.C) and event['credits']==charge(r.C),'bank charges')
    need(event['rom_bytes']==front.traffic,'bank ROM')
    return r.peak,r.mult


def _stop(f,e,slots):
    need(f.denied is not None and e['denied']==f.denied,'denied operation')
    need(e['status']==e['outcome']=='HOLD' and e['reason']=='budget','interrupt')
    need(not e['words'] and e['negative'] is None,'premature answer')
    need(e['units']==f.count and e['credits']==f.paid and e['rom_bytes']==f.traffic,'cut totals')
    need(e['attempts']==f.attempts and len(e['trace'])==len(f.trace),'cut attempts')
    for a,b in zip(e['trace'],f.trace,strict=True):
        need(dict(a,box=list(map(tuple,a['box'])),words=tuple(a['words']))==b,'cut trace')
    need(e['visits']==slots and e['virtual']==[],'cut visits')


def _inner(f,e,cap):
    visits=e['virtual']
    need(type(visits)is list and 1<=len(visits)<=15,'virtual count')
    tree,slots=f.body(len(visits))
    need(e['visits']==slots,'physical map')
    z=dict(e,credits=e['credits']-f.paid,rom_bytes=e['rom_bytes']-f.traffic,
           units={k:e['units'][k]-v for k,v in f.count.items()},visits=visits,
           trace=[dict(s,cost=s['cost']-f.paid)for s in e['trace']])
    if z['negative'] is not None:
        z['negative']=dict(z['negative'],cost=z['negative']['cost']-f.paid)
    if z['denied'] is None:
        peak,mult=A._full('Early',tree,f.buf,f.q,z)
    else:
        peak,mult=A._cut('Early',tree,f.buf,f.q,z,cap-f.paid)
    return max(f.peak,peak),mult


def verify(t,tree,buf,q,event,cap=CAP,stats=True):
    """Check a complete or interrupted query. Return True or raise ValueError.

    Pass stats=False for timing runs, whose explicit dispatch still reports peak.
    cap must match the original reader invocation. JSON-decoded events are accepted.
    """
    try:
        need(t in TAGS and type(stats)is bool,'policy')
        A._query('Early',tree,buf,q,cap,stats)
        e=event
        need(e['opens']==[] and set(e['units'])==set(G.TARIFF),'tariff fields')
        need(0<=e['credits']==charge(e['units'])<=cap and min(e['units'].values())>=0,'bill')
        need(1<=len(e['visits'])==len(set(e['visits']))<=15 and
             all(1<=i<=31 for i in e['visits']),'physical visits')
        f=Front(t,tree,buf,q,cap)
        try:
            f.route()
        except A._prefix.Stop:
            pass
        need(e['redirect']==f.redirect,'redirect')
        bounds=ceilings(t)
        need(f.paid<=bounds['max_dispatch'],'dispatch bound')
        dispatch_peak=f.peak
        if f.denied is not None:
            _stop(f,e,[1])
            widths=(f.peak,0)
        elif f.bank and f.redirect is not None:
            slots=[1,16+f.redirect//8]
            need(e['visits']==slots and e['virtual']==[],'bank slots')
            if e['denied'] is None:
                widths=_bank_full(f,e)
            else:
                try:
                    f.bank_sequence()
                except A._prefix.Stop:
                    pass
                _stop(f,e,slots)
                widths=(f.peak,f.mult)
        else:
            widths=_inner(f,e,cap)
        route='redirect' if f.redirect is not None else 'identity_dense' if tree[0]==3 else 'identity_other'
        need(e['credits']<=bounds[route] and widths[0]<=1023 and widths[1]<=511,'global limits')
        need((e['peak'],e['mult'])==(widths if stats else (dispatch_peak,0)),'width telemetry')
        return True
    except (KeyError,IndexError,TypeError,OverflowError,AttributeError) as exc:
        raise ValueError('malformed event') from exc

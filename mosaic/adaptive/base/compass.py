"""Compass 1. Source-only policy for Horizon's synthetic H=16 compact streams.
Use configure with a separately pinned, extracted Desktop Horizon v1.3.1.
Only prepare() sees raw bytes. Only query() receives a legal address.
"""
import sys,math,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import fold
def configure(root):
    global h
    sys.path.insert(0,str(Path(root).resolve()/'after13'))
    import harbor as h
    if h.shore.beam.public()!=fold.bank()[0]:raise ValueError("ROM mismatch")
    if h.shore.beam.build()[1]['price']!=39159:raise ValueError("startup")
def enforce(x):
    if not x:raise ArithmeticError("contract")
def sha(t):return hashlib.sha256(t).hexdigest()
def ray(m,sites):
    # All covariance sums retain multiplicity. Direction set compiled as loop bounds.
    o=m.op
    X=Y=A=B=C=0
    for x,y,(n,*_) in sites():
        s=o('Mult',x,n);t=o('Mult',y,n)
        X=o('Add',X,s);Y=o('Add',Y,t)
        A=o('Add',A,o('Mult',x,s));B=o('Add',B,o('Mult',x,t));C=o('Add',C,o('Mult',y,t))
    A=o('Sub',o('LShift',A,11),o('Mult',X,X))
    B=o('LShift',o('Sub',o('LShift',B,11),o('Mult',X,Y)),1)
    C=o('Sub',o('LShift',C,11),o('Mult',Y,Y))
    best=None
    for a in range(1,16):
        for b in range(-15,16):
            if not (9<=a+abs(b)<=16 and math.gcd(a,b)==1):continue
            p=o('Mult',a,a);q=o('Mult',b,b)
            d=o('Add',p,q)
            n=o('Add',o('Mult',A,p),o('Add',o('Mult',o('Mult',a,b),B),o('Mult',C,q)))
            if best is None or o('Lt',o('Mult',n,best[1]),o('Mult',d,best[0])):
                best=n,d,a,b
    return best[2:]
def directional(m,sites):
    o=m.op
    a,b=ray(m,sites)
    trace={'axis':[a,b],'claims':[]}
    lo=2048;hi=-2048;tot=[0]*4
    bins={}
    for x,y,row in sites():
        i=o('Add',o('Mult',a,x),o('Mult',b,y))
        if o('Lt',i,lo):lo=i
        hi=o('max',i,hi)
        if o('Gt',o('Sub',hi,lo),320):return [],trace
        z=bins.setdefault(i,[0]*5)
        for j in range(5):z[j]=o('Add',z[j],row[j])
        for j in range(4):tot[j]=o('Add',tot[j],row[1+j])
    trace['span']=o('Sub',hi,lo)
    anchors=[h.slant.c.anchor(o,t) for t in tot]
    K=508
    one=o('LShift',1,2*K);mask=o('Sub',o('LShift',1,K),1)
    def parts(t):return h.shore.beam.split(o,t,K,mask)
    z=one
    for j in range(104,0,-1):
        z=o('Add',one,o('FloorDiv',z,o('LShift',j,9)))
    base=parts(z);u=parts(one)
    # Two signed dot products on rebased scores, never form a wide numerator.
    L=[[0,0,0,0] for _ in range(2)];H=[[0,0,0,0] for _ in range(2)]
    for r in range(trace['span']+1):
        if r:u=parts(h.shore.beam.mul(o,*u,*base,K))
        for side,i in enumerate((o('Sub',hi,r),o('Add',lo,r))):
            row=bins.get(i)
            if not o('NotEq',int(row is not None),0):continue
            for j,(t,_,_) in enumerate(anchors):
                c=o('Sub',o('LShift',row[1+j],11),o('Mult',t,row[0]))
                H[side][j]=o('Add',H[side][j],o('Mult',u[0],c))
                L[side][j]=o('Add',L[side][j],o('Mult',u[1],c))
    guard=o('LShift',1,52)
    def sign(hh,ll):
        q=o('Add',hh,o('RShift',ll,K))
        if o('Gt',q,0):return 1
        if o('Lt',q,-1):return -1
        v=o('Add',o('LShift',q,K),o('BitAnd',ll,mask))
        if o('LtE',o('abs',v),guard):return 0
        return -1 if o('Lt',v,0) else 1
    terms=[]
    for j,(t,odd,e) in enumerate(anchors):
        neg,pos=[sign(H[i][j],L[i][j]) for i in range(2)]
        if not neg or not pos: continue
        tag=o('Mult',neg,1 if o('NotEq',neg,pos) else 2)
        for _ in range(8):m.debit('Add')
        terms.append((j,odd,e,a,b,tag,()))
        trace['claims'].append([j,t,neg,pos])
    return terms,trace

def prepare(raw,policy='Compass'):
    enforce(policy in ('Compass','Fold','Shore','Harbor','Ripple','Horner'))
    if policy=='Horner':
        t=h.shore.base.facet_horner.prepare(raw)
        return t,dict(route='Horner',packet=sha(t.packet),wire=sha(raw),setup=t.setup,reads=t.reads)
    p=(h.make(raw,16) if policy=='Harbor' else h.ripple.make(raw,16) if policy=='Ripple' else h.shore.make(raw,16))
    enforce(p.route in ('Shore','Ripple'))
    s=p.state
    setup=p.setup;reads=p.reads
    m=h.crest.Meter(600000)
    o=m.op
    meta={}
    if policy in ('Compass','Fold'):
        if o('Eq',s.light,4) and o('Eq',s.n,1024):
            packet,f=fold.prepare(raw)
            setup+=f['setup'];reads+=f['raw_bytes']
            meta.update(foldfee=f['setup'],foldwidth=f['width'],foldmult=f['mult'])
            if packet:
                return packet,dict(route='Fold',packet=sha(packet),wire=p.raw,setup=setup+m.credits,
                    reads=reads,used=len(packet),extra=m.credits,**meta)
        if policy=='Compass' and o('Gt',s.light,16) and o('Eq',s.packet[7]>>3,0):
            reads+=2*512*((s.used+511)//512)
            terms,meta=directional(m,lambda:h.ck.decode(s.packet))
            if terms:
                s=h.S.pack(s,terms)
                p=p._replace(state=s)
    return p,dict(route=p.route,packet=sha(s.packet),wire=p.raw,setup=setup+m.credits,
            reads=reads,used=s.used,extra=m.credits,prep_width=m.width,prep_mul=m.mul_width,**meta)
def bind(raw,policy,packet,pin):
    state,d=prepare(raw,policy)
    if pin!={'policy':policy,'version':1,'H':16,**d} or packet!=getbytes(state):raise ValueError('binding')
    return state
def getbytes(state):
    if type(state)is bytes:return state
    if hasattr(state,'state'):return state.state.packet
    return state.packet
def query(state,a,b,policy='Compass',cap=24576):
    enforce(type(a)is type(b)is type(cap)is int and 1<=abs(a)+abs(b)<=16 and 0<=cap<=24576)
    if type(state) is bytes:
        r=fold.ask(state,a,b,cap)
        return dict(y=r['y'],words=r['words'],risk=r['risk'] if r['words'] else 0,
            v=r['cost'],reads=r['reads']+512*r['visits'],visits=r['visits'],attempts=1,
            width=r['width'],mul=r['mult'],fixed=0)
    if policy=='Horner':r=h.shore.base.facet_read.ask(state,a,b,cap)
    else:r=(h.ask if policy=='Harbor' else h.ripple.ask if policy=='Ripple' else h.shore.ask)(state,a,b,cap)
    return dict(y=r['decision'],words=' '.join('%04x'%u for u in r['words']),risk=r['uncertain'],
        v=r['credits'],reads=r['public_reads']+512*r['visits'],visits=r['visits'],attempts=r['attempts'],
        width=r['width'],mul=r['mult'],fixed=len(r.get('fixes',())))


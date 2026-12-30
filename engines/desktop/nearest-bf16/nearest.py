"""Query a paired moment table and prove rounding on the actual BF16 grid.
No reference answers or producer programs. The checker needs only stdlib.
Usage: python3 -IBS nearest.py BASE check INPUT.json PROOF.json
       python3 -IB nearest.py BASE propose INPUT.json NEW_PROOF.json
"""
import os,sys,math,json
from types import SimpleNamespace as Bag
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run import readbase,put
from interpolate import need,distance
def eligible(st):
    if not st.side.paired:return False
    pairs=st.pairs
    need(sorted(i for p in pairs for i in p)==list(range(len(st.keys))) and
         len(pairs)==len(st.side.deltas)<=256 and all(b<=128 for b in st.side.deltas),'invalid partition')
    return True
def plan(L,st):
    if not eligible(st):return None
    import pivot
    if st.columns is None:L.standard_columns(st)
    mult=[0]*len(st.m)
    for i,j in st.pairs:
        u=math.gcd(st.m[i],st.m[j])
        mult[i]=st.m[i]//u;mult[j]=st.m[j]//u
    cols=[[(i,v*mult[i]) for i,v in c] for c in st.columns]
    proxy=Bag(side=st.side,keys=st.keys,pairs=st.pairs,m=[1]*len(st.m),columns=cols)
    try:result=pivot.plan(L,proxy)
    except (ArithmeticError,pivot.np.linalg.LinAlgError):return None
    return mult,result
def propose(st,x,info):
    if info is None:return None
    import pivot
    scales,system=info
    p=Bag(R=[t*u for t,u in zip(x.R,scales,strict=True)])
    try:
        with pivot.np.errstate(invalid='raise',over='raise',divide='raise'):
            packet,reason=pivot.propose(st,p,system)
    except (ArithmeticError,pivot.np.linalg.LinAlgError):return None
    if packet is None or any(abs(t)>=1<<62 for t in packet[1]):return None
    return packet
def prove(L,st,x,packet):
    if packet is None:
        return dict(status='HOLD',original='HOLD',hex=None,terms=0,reason='no proof')
    need(eligible(st) and type(packet)==list and len(packet)==2,'not a paired packet')
    ids,co=packet
    need(type(ids)==type(co)==list and len(ids)==len(co)<=len(st.pairs) and
        all(type(i)==int and 0<=i<6489 for i in ids) and len(set(ids))==len(ids)
        and all(type(t)==int and 0<abs(t)<1<<62 for t in co),'bad coefficient or feature ID')
    if st.columns is None:L.standard_columns(st)
    r,H=st.residual(x,ids,co)
    H=list(H)
    err=0
    for (i,j),v in zip(st.pairs,st.side.deltas,strict=True):
        h=st.m[j]*r[j]
        if v:H[(v-1)%64]+=h*(1 if v<=64 else -1)
        err+=abs(st.m[i]*r[i]-h)
    # The two charges use the same bound on the true physical integers.
    charge=16*(err+st.n*L.E)
    a=x.D-st.n*L.E;b=x.D+st.n*L.E
    need(0<a<=b,'denominator')
    W=16*a*b
    lower=[min((h-charge)*a,(h-charge)*b) for h in H]
    upper=[max((h+charge)*a,(h+charge)*b) for h in H]
    box=[(l*L.S,h*L.S) for l,h in zip(lower,upper,strict=True)]
    N=distance(box,[0]*64,W);D=distance(box,x.Z,W)
    tag='PASS' if 100*D[1]<=N[0] else 'MISS' if 100*D[0]>N[1] else 'HOLD'
    ans=dict(status='HOLD',original=tag,hex=None,terms=len(ids),charge=charge,
             bits=max([0]+[abs(v).bit_length() for v in co]))
    if tag=='PASS':
        return dict(ans,status='kept',hex=L.payload(x.Z))
    if tag!='MISS':return dict(ans,reason='unresolved original')
    y=tuple(L.cast(h,W) for h in lower)
    if any(L.cast(h,W)!=v for h,v in zip(upper,y,strict=True)):
        return dict(ans,reason='rounding cell overlap')
    if distance(box,y,W)[1]*40000>N[0]:return dict(ans,reason='quality not established')
    need(y!=x.Z,'unchanged miss')
    return dict(ans,status='replaced',hex=L.payload(y))
def check(L,st,meta,qs,proof):
    need(type(proof)==list and len(proof)==len(qs),'coverage')
    rows=[]
    for q,x,p in zip(qs,st.queries(qs),proof,strict=True):
        uid=L.query_identity(meta['seal'],x,*q[1:])
        need(type(p)==list and len(p)==2 and uid==p[0],'wrong question')
        r=prove(L,st,x,p[1])
        rows.append(dict(key=q[0],id=uid,old_hex=L.payload(x.Z),**r))
    return rows
def invent(L,st,meta,qs,info):
    return [[L.query_identity(meta['seal'],x,*q[1:]),propose(st,x,info)] for q,x in zip(qs,st.queries(qs),strict=True)]
def use(L,doc,packet=None):
    rs,qs=L.inputs(doc)
    st,m=L.seal(rs,L.coeffs(L.ROOT/'sources'))
    head=dict(protocol='Lantern-pair-round-1',input_hash=L.phash(doc),state=m,contracts=[10,200])
    if packet is None:
        proof=invent(L,st,m,qs,plan(L,st))
    else:
        need(type(packet) is dict and set(packet)==set(head)|{'proof','rows'},'schema')
        need(L.canonical(head)==L.canonical({k:packet[k] for k in head}),'identity')
        proof=packet['proof']
    out=dict(head,proof=proof,rows=check(L,st,m,qs,proof))
    if packet is not None:need(L.canonical(packet)==L.canonical(out),'output mismatch')
    return out
if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)!=5 or sys.argv[2] not in ('propose','check'):raise SystemExit(__doc__)
    L=readbase(Path(sys.argv[1]));source,dest=map(Path,sys.argv[3:])
    doc=L.parse(source)
    if sys.argv[2]=='propose':
        need(not dest.resolve().is_relative_to(Path(sys.argv[1]).resolve()),'keep base release unchanged')
        obj=use(L,doc);use(L,doc,json.loads(L.canonical(obj)));put(dest,obj)
    supplied=L.parse(dest);need(type(supplied)==dict,'packet')
    checks=use(L,doc,supplied)
    print(json.dumps(dict(source=checks['input_hash'],status=[r['status'] for r in checks['rows']],
                          terms=sum(r['terms'] for r in checks['rows'])),sort_keys=True))

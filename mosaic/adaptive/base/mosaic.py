"""Mosaic 1: geometry-only preselection. One public bank per stream. H=16.
Requires trusted preparation from independently identified, canonical raw bytes.
"""
import sys,struct,hashlib
from pathlib import Path
K=Path(__file__).resolve().parent
sys.path.insert(0,str(K))
import fold as F, compass as C, mend
ok=F.check
sha=lambda b:hashlib.sha256(b).hexdigest()
def configure():
    C.configure(K/'original')
    ok(F.bank()[1]['credits']==14042)
def unpack(w):
    ok(type(w)is bytes and len(w)==20480 and not any(w[14336:]))
    for j in range(0,14336,7):
        t=int.from_bytes(w[j:j+7],'little')
        r=tuple(((t>>i)&511)-128 for i in range(0,54,9))
        ok(t<1<<54 and max(r)<=128)
        yield r

def add(m,A,B,op='Add'):
    for j,t in enumerate(B): A[j]=m(op,A[j],t)

def scaffold(fields,cols,ax,m):
    # Infer partial columns by comparing their intersection. No assumption about
    # the true contents of a missing site. A guess is always subtracted in full.
    P=[];ids=[];shifts=[];holes=[];out=[]
    for k in cols:
        lo=(k,-128) if ax==0 else (-128,k)
        dx=int(lo not in fields)
        shifts.append((k,dx))
        row=[]
        for x in range(-128,128):
            key=(k,x+dx) if ax==0 else (x+dx,k)
            t=fields.get(key)
            if t is not None and not m('Eq',t[0],2):return
            row.append(t)
            if t is None:holes.append((key,len(shifts)-1,x+128))
        ids.append(0)
        for j in range(1,5):
            q=[v[j] if v is not None else None for v in row]
            for i,p in enumerate(P):
                if all(u is None or v is None or m('Eq',u,v) for u,v in zip(p,q)):
                    for pos,z in enumerate(q):
                        if z is not None:p[pos]=z
                    break
            else:
                if m('GtE',len(P),8):return
                i=len(P);P.append(q)
            ids.append(i+1)
    for k,r in fields.items():
        short,long=k[ax],k[1-ax]
        if short not in cols:out.append((*k,*r));continue
        j=cols.index(short);dx=shifts[j][1]
        if m('Lt',long,dx-128) or m('Gt',long,dx+127):out.append((*k,*r))
    if m('Gt',len(holes),16) or m('Gt',m('Add',len(out),len(holes)),32):return
    def val(i,t):return P[ids[5*i+t]-1]
    for k,i,l in holes:
        out.append((*k,-2,*(m('USub',val(i,j)[l] or 0) for j in range(1,5))))
    if not out:return
    # Count profile is implicit, headers use a different version tag.
    colsbits=bytes(ids)
    header=b'MSW1'+bytes([ax,len(P),len(out)])+b''.join(struct.pack('<hB',*z) for z in shifts)+colsbits
    ok(len(header)==39)
    return header+b''.join(struct.pack('<256h',*(t or 0 for t in q)) for q in P)+b''.join(struct.pack('<7h',*z) for z in out)

def readwide(p):
    ax,n,c=p[4:7]
    ok(ax<=1 and 1<=n<=8 and len(p)==39+512*n+14*c and 1<=c<=32 and max(p[19:39])<=n)
    blk=(bytes((ax,n+1))+p[7:39]).ljust(64,b'\0')+b'\x02\x00'*256+p[39:39+n*512]
    return blk,list(struct.iter_unpack('<7h',p[39+n*512:])),(0,0,0),[0]*4


def template(w,m):
    # No access to queries, labels or displacement log. Histogram indices are structural.
    fields={};groups=[{},{}]
    for x,y,*v in unpack(w):
        xy=x,y
        r=fields.get(xy)
        if m('Eq',int(r is None),1):
            r=fields[xy]=[0]*5
            for t,d in enumerate((x,y)):
                groups[t][d]=m('Add',groups[t].get(d,0),1)
        add(m,r,[1,*v])
    for ax,g in enumerate(groups):
        if m('Lt',len(g),5) or m('Gt',len(g),20):continue
        cols=[x for x in g if m('GtE',g[x],240)]
        if not m('Eq',len(cols),4): continue
        # A one-hole hint activates the previous one-site definition first.
        if (m('Eq',len(g),5) and all(m('GtE',g[x],255) for x in cols)
             and any(m('Eq',t,1) for t in g.values())):
            cnt=0
            for x in cols:
                if m('Eq',g[x],255):cnt=m('Add',cnt,1)
            if m('Eq',cnt,1):return 'one'
        for start in (-128,-127):
            res={k:list(v) for k,v in fields.items()}
            prof=[]
            for j in range(start,start+256):
                key=[(x,j) if ax==0 else (j,x) for x in cols]
                # Any two-row sample is legal. Disagreement becomes a signed edit.
                p=next((fields[k] for k in key if k in fields and m('Eq',fields[k][0],2)),[2,0,0,0,0])
                prof.append(p)
                for k in key:add(m,res.setdefault(k,[0]*5),p,'Sub')
            changes=[(*k,*r) for k,r in res.items() if any(m('NotEq',c,0) for c in r)]
            if not (m('GtE',len(changes),1) and m('LtE',len(changes),32)):continue
            if any(m('Gt',m('abs',c),32767) for c in [t for r in changes for t in r[2:]]):continue
            # Exact ratio witnesses for all keys and for each axial projection.
            # A bit proves V_s*2048 == count_s*total for each contributing score class.
            ab=[{},{}];total=[0]*5
            for (x,y),r in fields.items():
                add(m,total,r)
                for t,q in enumerate((x,y)):add(m,ab[t].setdefault(q,[0]*5),r)
            masks=[]
            for B in (fields,*ab):
                mask=0
                for j in range(1,5):
                    if all(m('Eq',m('LShift',v[j],11),m('Mult',v[0],total[j])) for v in B.values()):
                        mask|=1<<(j-1)
                masks.append(mask)
            # The count column is implicit. Exact-equal signed value columns share storage.
            P=[];ids=[]
            for r in list(zip(*prof))[1:]:
                idx=next((i for i,p in enumerate(P) if all(m('Eq',u,v) for u,v in zip(p,r))),None)
                if idx is None:idx=len(P);P.append(r)
                ids.append(idx)
            head=struct.pack('<4sBBbB4h4B3B4i',b'MSC1',ax,len(P),start,len(changes),*cols,*ids,*masks,*total[1:])
            return head+b''.join(struct.pack('<256h',*p) for p in P)+b''.join(struct.pack('<7h',*c) for c in changes)
        u=scaffold(fields,cols,ax,m)
        if u:return u
    return None

def unpack_plan(p):
    if p[:4]==b'MSW1':return readwide(p)
    magic,ax,n,start,c,*r=struct.unpack_from('<4sBBbB4h4B3B4i',p)
    ok(magic==b'MSC1' and ax in (0,1) and 1<=n<=4 and start in (-128,-127) and 1<=c<=32 and len(p)==39+512*n+14*c)
    ok(max(r[4:8])<n)
    # Structural expansion to the frozen Fold field layout. No floating point.
    blk=bytes((ax,n+1))+b''.join(struct.pack('<hB',x,start+128) for x in r[:4])
    blk+=bytes([0]+[i+1 for i in r[4:8]])*4
    blk=blk.ljust(64,b'\0')+b'\x02\x00'*256+p[39:39+n*512]
    return blk,list(struct.iter_unpack('<7h',p[39+n*512:])),r[8:11],r[11:]

def exact(m,t):
    # Nearest BF16 to t / 2^18. 0 is canonical +0.
    if m('Eq',t,0):return 0
    n=m('abs',t)
    h=m('Sub',m('bit_length',n),8)
    if m('Gt',h,0):
        u=m('RShift',n,h)
        gap=m('Sub',m('LShift',m('Sub',n,m('LShift',u,h)),1),m('LShift',1,h))
        if m('Gt',gap,0) or (m('Eq',gap,0) and m('BitAnd',u,1)):u=m('Add',u,1)
    else:u=m('LShift',n,m('USub',h))
    k=m('Add',m('LShift',m('Add',h,115),7),u)
    return m('Add',k,32768) if m('Lt',t,0) else k

def gate(m,Z,mask,t):
    # Same thresholds as Fold. Exact zero lanes contribute no squared residual.
    D,*V=Z;ok(D>0)
    words=[];risk=0;peak=0;chunks=[];dh=F.limbs(m,D)
    for j,v in enumerate(V):
        if mask>>j&1:
            w=exact(m,t[j]);words.append(w)
            if w:peak=m('LShift',D,4) # magnitude >=2^115 least units
            continue
        p=m('LShift',m('abs',v),126)
        peak=m('max',peak,p)
        n=m('FloorDiv',p,D)
        h=m('max',0,m('Sub',m('bit_length',n),8))
        r=m('RShift',n,h)
        step=m('LShift',D,h)
        k=m('LShift',m('Add',m('LShift',m('Mult',dh[0],r),408),m('Mult',dh[1],r)),h)
        gap=m('Sub',m('LShift',m('Sub',p,k),1),step)
        if m('LtE',p,1<<176) or m('LtE',m('abs',gap),1<<177):risk|=1<<j
        if m('Gt',gap,0) or (m('Eq',gap,0) and m('BitAnd',r,1)):
            r=m('Add',r,1);k=m('Add',k,step)
        word=m('Add',m('LShift',h,7),r)
        words.append(m('Add',32768,word) if m('Lt',v,0) else word)
        chunks.append((p,k))
    if m('GtE',peak,m('Sub',m('LShift',D,4),D)) or not chunks:
        return 'YES',tuple(words),risk
    if m('Gt',peak,1<<176) and m('Lt',m('LShift',m('Add',peak,1<<176),1),D):
        return 'IMPOSSIBLE',(),0
    if risk:return 'HOLD',(),risk
    total=0
    for p,k in chunks:
        e=m('Sub',p,k)
        diff=m('Add',m('LShift',e,3),m('LShift',e,1))
        total=m('Add',total,F.times(m,F.limbs(m,m('Sub',diff,p)),F.limbs(m,m('Add',diff,p))))
    if m('LtE',total,-(1<<214)):return 'YES',tuple(words),0
    if m('GtE',total,1<<214):return 'IMPOSSIBLE',(),0
    return 'HOLD',(),0

def ask(p,a,b,cap=24576,merge=True,witness=True):
    ok(type(a)is type(b)is type(cap)is int and 1<=abs(a)+abs(b)<=16 and 0<=cap<=24576)
    m=F.Meter(cap);rom=F.ROM(m)
    blk,delta,masks,tot=unpack_plan(p)
    groups=[];used=0;dead=0
    try:
        A=F.sums(m,rom,blk,a,b)
        table={}
        for x,y,*r in delta:
            s=m('Add',m('Mult',x,a),m('Mult',y,b))
            if merge and m('Eq',int(s in table),1):
                add(m,table[s],r)
            else:
                groups.append((s,r));table[s]=r
        for s,r in groups:
            if merge and not any(m('NotEq',t,0) for t in r):
                dead+=1; continue
            u=F.times(m,rom.lookup(m('Add',264,m('RShift',s,8))),rom.lookup(m('BitAnd',s,255)))
            hi,lo=F.limbs(m,u);used+=1
            for j,c in enumerate(r):
                if not m('Eq',c,0):
                    t=m('Add',m('LShift',m('Mult',hi,c),408),m('Mult',lo,c))
                    A[j]=m('Add',A[j],t)
        mask=masks[1 if m('Eq',b,0) else 2 if m('Eq',a,0) else 0] if witness else 0
        y,W,risk=gate(m,A,mask,tot)
    except F.Stop:y,W,risk='HOLD',(),15
    vis=(len(p)+511)//512
    return dict(y=y,words=' '.join('%04x'%x for x in W),risk=risk if W else 0,v=m.cost,
          width=m.wide,mul=m.mul,visits=vis,reads=rom.read+vis*512,
          terms=len(delta),factors=used,cancelled=dead,attempts=1)

def build(w,baseline=False):
    bill=F.Meter(1400000)
    state=None;z=0;reads=0
    if not baseline:
        state=template(w,bill)
        reads+=20480
        if state=='one':
            state,d=mend.build(w)
            reads+=d['reads'];z+=d['setup']
            if state:route='Mend'
        elif state:route='Mosaic'
    if not state:
        state,d=C.prepare(w,'Compass')
        route='Compass'
        reads+=d['reads'];z+=d['setup']
    blob=C.getbytes(state)
    ok(len(blob)<=15872)
    return (route,state),dict(wire=sha(w),packet=sha(blob),route=route,setup=z+bill.cost,
       bank=39159 if route=='Compass' else 14042,prep_reads=reads,packet_bytes=len(blob),
       scan_bits=bill.wide,scan_mul=bill.mul)

def query(obj,a,b,cap=24576):
    kind,p=obj
    if kind=='Compass':return C.query(p,a,b,'Compass',cap)
    if kind=='Mend':return mend.ask(p,a,b,cap)
    ok(kind=='Mosaic')
    return ask(p,a,b,cap)


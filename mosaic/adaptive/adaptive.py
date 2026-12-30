"""Mosaic 1.1. Fixed packets. Metered score collisions and deferred limb sums."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'base'))
import mosaic as M
F=M.F
need=F.check

def apply(m,rom,A,delta,a,b,mode):
    # An insertion order table is structural. Charge one membership comparison
    # except for the first site, whose score cannot have occurred.
    groups={}
    it=iter(delta)
    def dot(x,y):return m('Add',m('Mult',x,a),m('Mult',y,b))
    if mode=='split':
        work=[(dot(x,y),r) for x,y,*r in delta]
    else:
        work=detect(groups,it,m,dot)
    return finish(m,rom,A,delta,work,mode)

def detect(groups,it,m,dot):
    x,y,*r=next(it)
    groups[dot(x,y)]=r
    for x,y,*r in it:
        s=dot(x,y)
        if m('Eq',int(s in groups),1):
            M.add(m,groups[s],r)
        else:
            groups[s]=r
    return groups.items()

def finish(m,rom,A,delta,groups,mode):
    # Scan each final coefficient once. A full cancellation needs no ROM read.
    weights=[]
    jobs=[]
    for s,r in groups:
        for j,c in enumerate(r):
            if m('NotEq',c,0):break
        else:continue
        w=F.times(m,rom.lookup(m('Add',264,m('RShift',s,8))),rom.lookup(m('BitAnd',s,255)))
        k=len(weights)
        weights.append(F.limbs(m,w))
        jobs.append((k,j,c))
        for i in range(j+1,5):
            if m('NotEq',r[i],0):jobs.append((k,i,r[i]))
    # No online timing, second evaluation, alternative packet or oracle.
    deferred=mode!='fused' and m('GtE',len(jobs),10)
    if deferred:
        H=[0]*5;L=[0]*5
        for k,j,c in jobs:
            hi,lo=weights[k]
            H[j]=m('Add',H[j],m('Mult',hi,c))
            L[j]=m('Add',L[j],m('Mult',lo,c))
        # All five, also when both limbs vanish. At most 35 credits.
        for j in range(5):
            A[j]=m('Add',A[j],m('Add',m('LShift',H[j],408),L[j]))
    else:
        for k,j,c in jobs:
            hi,lo=weights[k]
            t=m('Add',m('LShift',m('Mult',hi,c),408),m('Mult',lo,c))
            A[j]=m('Add',A[j],t)
    return len(delta)-len(groups),len(groups)-len(weights),len(jobs),int(deferred),len(weights)

def ask(p,a,b,cap=24576,mode='adaptive'):
    need(type(a)is type(b)is type(cap)is int and 1<=abs(a)+abs(b)<=16 and 0<=cap<=24576)
    need(mode in ('adaptive','fused','split'))
    m=F.Meter(cap);rom=F.ROM(m)
    blk,delta,masks,tot=M.unpack_plan(p)
    info=(0,0,0,0,0)
    try:
        A=F.sums(m,rom,blk,a,b)
        info=apply(m,rom,A,delta,a,b,mode)
        mask=masks[1 if m('Eq',b,0) else 2 if m('Eq',a,0) else 0]
        y,W,risk=M.gate(m,A,mask,tot)
    except F.Stop:y,W,risk='HOLD',(),15
    vis=(len(p)+511)//512
    return dict(y=y,words=' '.join('%04x'%x for x in W),risk=risk if W else 0,v=m.cost,
          width=m.wide,mul=m.mul,visits=vis,reads=rom.read+vis*512,
          terms=len(delta),attempts=1,**dict(zip(('hits','cancelled','jobs','batch','factors'),info)))

def query(state,a,b,cap=24576,mode='adaptive'):
    route,p=state
    if route!='Mosaic' or mode=='frozen':return M.query(state,a,b,cap)
    if mode=='direct':return M.ask(p,a,b,cap,merge=False)
    return ask(p,a,b,cap,mode)


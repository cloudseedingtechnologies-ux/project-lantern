"""Test-only synchronous buffered read pilot on immutable single-generation fixtures.
Exactly 4 retained payload blocks for the cached arms. Never use for timing.
"""
import argparse
import sys
from pathlib import Path
import ctypes as c
import json
from hashlib import sha256
import math
import os
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from replay_prefix import run,check

B=4096
HOOK=c.CFUNCTYPE(c.c_ssize_t,c.c_int,c.c_void_p,c.c_size_t,c.c_long)
ARMS={'pf4':4,'pf8':8,'header4':4,'header8':8,'tail4':4,'adaptive':4,'hint':4,'recent':4}
class Slot:
    def __init__(self,policy):
        self.policy=policy
        self.keep={}
        self.k=0
    def begin(self,fd,truth):
        self.fd=fd
        self.truth=truth # test oracle only, never used to answer a read
        self.issued=[]
        self.asked=[]
        self.seen={}
        self.err=None
    def read(self,fd,ptr,n,off):
        try:
            check(fd==self.fd and not off%B and not n%B and n>0 and off>=0 and off+n<=24*B,'read bounds')
            lo, hi = off//B,(off+n)//B
            self.asked.append((lo,hi))
            i=lo
            while i<hi:
                if i in self.keep:
                    self.seen[i]=self.keep[i]
                    i+=1
                else:
                    j=i+1
                    while j<hi and j not in self.keep:
                        j+=1
                    buf=os.pread(fd,(j-i)*B,i*B)
                    check(len(buf)==(j-i)*B,'short read')
                    self.issued.append((i,j))
                    for m in range(i,j):
                        self.seen[m]=buf[(m-i)*B:(m-i+1)*B]
                    i=j
            output=b''.join(self.seen[i] for i in range(lo,hi))
            check(output==self.truth[off:off+n],'byte mismatch')
            c.memmove(ptr,output,n)
            return n
        except BaseException as exc:
            self.err=str(exc)
            return -1
    def commit(self):
        if self.policy in ('adaptive','hint'):
            self.k=max(self.k,min(4,max(self.seen)+1-16))
        if self.policy.startswith('header') or self.policy=='adaptive':
            self.keep={i:self.seen[i] for i in range(4)}
        elif self.policy=='tail4':
            # As the fetched second stripe grows, slide the retained 4-block
            # interval to the right. Never discard D2 on a shallow query.
            self.k=max(self.k,min(4,max(self.seen)+1-16))
            available={**self.keep,**self.seen}
            self.keep={i:available[i] for i in range(12+self.k,16+self.k)}
        check(len(self.keep) in (0,4),'retention cap')
        self.seen.clear() # only the retained blocks survive the query
        return [list(z) for z in self.issued]

def generate(q,idx,t):
    if not t: return q.copy()
    # 15 deterministic sign perturbations. No real decode distribution implied.
    key=('Lantern70/%d/%d'%(idx,t)).encode()
    s=np.array([1 if sha256(key+b'/'+str(j).encode()).digest()[0]&1 else -1
                for j in range(q.size)],dtype='<i8').reshape(q.shape)
    y=q+s*(np.abs(q)//4)
    check(np.max(np.abs(y)) < 1<<45,'query outside contract')
    return np.ascontiguousarray(y)

def split_witness(rd):
    a=(c.c_uint64*2)()
    rd.witness.argtypes=[c.POINTER(c.c_uint64)]
    rd.witness.restype=None
    rd.witness(a)
    w=[1<<38,3<<34]+[0]*126
    def best(narrow):
        candidates=[]
        for offset in (sum(w),128*sorted(w)[64]):
            d=sorted((abs(128*u-offset) for u in w),reverse=True)
            ceilroot=lambda n: math.isqrt(n)+(math.isqrt(n)**2!=n)
            candidates += [((ceilroot(25*sum(v*v for v in d))+127)//128,0),(0,(4*sum(d)+127)//128)]
            # Only k=1 can enter the interior branch since 2*16>25.
            tail=sum(v*v for v in d[1:])
            if 9*d[1]**2<=16*tail<=9*d[0]**2:
                q=16*tail//9
                x=max(d[1],min(d[0],math.isqrt(q%(1<<64) if narrow else q)))
                candidates.append(((ceilroot(25*(tail+x*x))+127)//128,(4*(d[0]-x)+127)//128))
        return min(candidates,key=sum)
    check(tuple(a)==best(True) and sum(a)>sum(best(False)),'width witness')
    return dict(weights_nonzero=w[:2],sp=5,R=4,leak=0,legacy_AB=list(a),
                corrected_AB=list(best(False)),delta=sum(a)-sum(best(False)))

def main(a):
    raw=[]
    spike=[]
    trial=c.CDLL(str(a.trial.resolve()))
    trial.set_read_hook.argtypes=[HOOK]
    trial.set_read_hook.restype=None
    def visit(idx,label,q,hk,hv,rd,fd,stripe):
        h=len(q)
        trial.stream68.argtypes=rd.stream68.argtypes
        trial.stream68.restype=c.c_int
        def call(lib,pf,query):
            out=np.zeros((h,64),dtype='<i8')
            report=np.zeros(9,dtype='<u4')
            rc=lib.stream68(fd,0,len(stripe),pf,hk.ctypes.data,hv.ctypes.data,len(hk),
                            query.ctypes.data,h,10,1,out.ctypes.data,report.ctypes.data)
            return rc,list(map(int,report)),out.tobytes()
        def replay(visits,results):
            # Frame switch creates a new slot in each arm. No prior bytes or metadata.
            slots={k:Slot(k) for k in ARMS}
            hooks={k:HOOK(v.read) for k,v in slots.items()}
            for visit,t in enumerate(visits):
                y=generate(q,idx,t)
                rc,ref,out=call(rd,4,y)
                check(rc==0,('control',label,t,rc))
                rec=dict(frame=idx,heads=h,visit=visit+1,report=ref,q45=sha256(out).hexdigest(),issued={})
                for nm,pf in ARMS.items():
                    st=slots[nm]
                    if nm in ('adaptive','hint','recent'):
                        # State is exclusively from earlier visits. Current depths never enter the decision.
                        pf=4+st.k
                    st.begin(fd,stripe)
                    trial.set_read_hook(hooks[nm])
                    rc,r,b=call(trial,pf,y)
                    trial.set_read_hook(HOOK())
                    check(rc==0 and st.err is None and r[:7]==ref[:7] and b==out,(nm,label,t,st.err,rc))
                    check(len(st.asked)==r[8] and sum(j-i for i,j in st.asked)==r[7],'logical I/O')
                    if pf==4: check(r==ref,'pf4 reader parity')
                    rec['issued'][nm]=st.commit()
                    if nm=='recent':
                        # Use the committed depth vector. Issued bytes include speculation.
                        st.k=max(0,min(4,max(4*d-i for i,d in enumerate(r[:4]))-4))
                def lengths(k):
                    return [j-i for i,j in rec['issued'][k]]
                check(lengths('adaptive')==lengths('tail4'), (label,t,'different request sizes'))
                expected=lengths('adaptive')
                if visit:
                    expected[0]+=4
                check(lengths('hint')==expected,(label,t,'unexpected header delta'))
                results.append(rec)
        replay(range(16),raw)
        if idx==8:
            # Retrospective adverse stress. Visit 3 reached seven value blocks.
            replay([0,2]+[0]*14,spike)
    run(a,visitor=visit)
    check(len(raw)==288,'probe count')
    summary={}
    for h in (1,3):
        for n in (1,2,4,8,16):
            rows=[r for r in raw if r['heads']==h and r['visit']<=n]
            d={}
            for k in ARMS:
                seqs=[r['issued'][k] for r in rows]
                d[k]=dict(queries=len(rows),blocks=sum(j-i for s in seqs for i,j in s),
                          calls=sum(map(len,seqs)),one_read=sum(len(s)==1 for s in seqs))
            summary[f'{h}h_R{n}']=d
    check(len(spike)==16,'shock count')
    shock={}
    for k in ARMS:
        seqs=[r['issued'][k] for r in spike]
        shock[k]=dict(blocks=sum(j-i for s in seqs for i,j in s),calls=sum(map(len,seqs)))
    return dict(shock=shock,shock_queries=spike,split_witness=split_witness(trial),summary=summary,
                counts=dict(queries=len(raw),arm_runs=len(raw)*len(ARMS)),queries=raw)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ('v68','trial','palette','inputs'):
        parser.add_argument('--'+k,required=True,type=Path)
    print(json.dumps(main(parser.parse_args()),sort_keys=True,separators=(',',':')))

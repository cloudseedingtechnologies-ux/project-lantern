"""MirrorLive. Drop-in derivative of the separately pinned Mirror v1 preparer.

Only the projected mask builder and its invoice differ. No edits to the
original modules, weight table, revision choices, packet or online reader.
"""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
from collections import Counter
from hashlib import sha256
SOURCE=Path(__file__).resolve().with_name('paired.py')
MIRROR='a5eaeca5eb7eff9eb239c7cf8e96a242032fca8ac2c396c1dc4e9cb943caec5e'
if sha256(SOURCE.read_bytes()).hexdigest()!=MIRROR:raise ValueError('Mirror source')
_spec=importlib.util.spec_from_file_location('mirror_stage',SOURCE)
p=importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(p)
source,adapter,initialize,need=p.source,p.adapter,p.initialize,p.need
PUBLIC_SHA,STARTUP,PIN=p.PUBLIC_SHA,p.STARTUP,p.PIN
class Witness:
    def __init__(self,original):
        self.original=original
        self.generation=0
        self.stamps=None
        self.slots=None
        self.total_live=0
    def __call__(self,rows,q):
        if q is None:return self.original(rows,None)
        if self.stamps is None:
            self.stamps=bytearray(4097)
            self.slots=[None]*4097
        self.generation+=1
        g=self.generation
        need(g<=255,'ray count')
        a,b=q
        xcode=[2048]*257;ycode=[0]*257
        for k in range(1,129):
            xcode[128+k]=xcode[127+k]+a
            xcode[128-k]=xcode[129-k]-a
            ycode[128+k]=ycode[127+k]+b
            ycode[128-k]=ycode[129-k]-b
        active=[]
        for x,y,i,j,k,l in rows:
            t=xcode[x+128]+ycode[y+128]
            if self.stamps[t]!=g:
                self.stamps[t]=g
                self.slots[t]=[i,j,k,l]
                active.append(t)
            else:
                v=self.slots[t]
                v[0]+=i;v[1]+=j;v[2]+=k;v[3]+=l
        mask=0
        for j in range(4):
            if not any(self.slots[t][j]for t in active):mask+=1<<j
        self.total_live+=len(active)
        return mask
def invoice(w,c,eligible):
    need(w.generation==c,'projections')
    # First row initializes the four sums. Each further row costs four
    # additions. Four final tests per unique score. These total 4*2048.
    # Charge both tick offsets, score addition and an upper allowance for
    # the live-list cursor. Assign the 4,097-tag clear one unit per byte.
    n=w.total_live
    return Counter(Add=(256+3*2048+4+1)*c+4*(2048*c-n)+n+4097*int(bool(c)),
                   Sub=256*c,Compare=2048*c+4*n+c+1,
                   BitAnd=eligible,LShift=4*c)
def base(raw,sp):
    b=sp._build.b
    witness=Witness(b.atlas['_witness'])
    # Private view with one replaced callable. Original pricing and contents
    # remain intact and can be run concurrently in the same interpreter.
    view=SimpleNamespace(**vars(b))
    view.atlas=dict(b.atlas,_witness=witness)
    harness=SimpleNamespace(unpack=sp.unpack,initialize=sp.initialize,
             _build=SimpleNamespace(b=view,cost=sp._build.cost))
    pkt,meta,rows=p.base(raw,harness)
    c=meta['zero_probes'];eligible=meta['eligible']
    old=Counter(Add=(6*2048+4+4*4097)*c,Compare=(4*4097)*c,
                Mult=2*2048*c,LShift=4*c,BitAnd=eligible,Sub=0)
    new=invoice(witness,c,eligible)
    cost=sp._build.cost
    u=Counter(meta['units'])
    u.subtract(old);u.update(new)
    need(min(u.values())>=0 and cost(old)==meta['charges']['projected_witness'],'old witness')
    meta['mirror1_quartz']=meta['credits']
    meta['credits']=cost(u)
    meta['units']=dict(u)
    meta['charges']['projected_witness']=cost(new)
    meta['projected_sites']=witness.total_live
    need(meta['credits']==sum(meta['charges'].values()),'new witness')
    return pkt,meta,rows
def prepare_wire(raw,sp=None):
    sp=source(sp)
    a,m,rows=base(raw,sp)
    r=sp.initialize()
    pkt,s=sp._build.extend(rows,r,a)
    return sp._State(pkt,dict(**s,original=m,estimate=m['credits']+s['extra_estimate']),r)
def prepare(rows,sp=None):
    sp=source(sp)
    return prepare_wire(sp.pack(rows),sp)
def describe(state,sp=None):
    sp=source(sp)
    z=p.describe(state,sp)
    z['method']='MirrorLive1'
    z['pins']['paired']=MIRROR
    z['mirror1_setup']=z['mirror']['mirror1_quartz']+z['extension']
    return z

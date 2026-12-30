"""Facet. Rounded-odd interval cells before Quartz loses small lanes.

Use a private view of the pinned MirrorLive numerical schedule and the
existing Split tail. No output words, acceptance flags or future query
choices enter this preparation. Call receive once before using the reader.
"""
from pathlib import Path
from collections import namedtuple, Counter
from types import FunctionType, SimpleNamespace
from hashlib import sha256
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'horizon_fix'))
import hybrid as hy
from spectrum import old
sp=hy.sp
M=sp._visit.h.M
Plan=namedtuple('Plan','packet rom raw setup reads mode details')
def check(x,t):
    if not x:raise ValueError(t)
def sha(b):return sha256(b).hexdigest()
class Meter(M.Meter):
    def __init__(self,budget,rom):
        self.maxmul=self.maxwidth=0
        super().__init__(budget,rom)
    def op(self,k,*xs):
        if k=='Mult':
            self.maxmul=max(self.maxmul,*(t.bit_length() for t in xs))
            check(self.maxmul<=511,'multiplier')
        y=super().op(k,*xs)
        self.maxwidth=max(self.maxwidth,y.bit_length())
        return y
def view(obj,**kw):
    return SimpleNamespace(**dict(vars(obj),**kw))
def header(i):
    return (i//46)*512+(i%46)*11
def main_address(i):
    return 512*(i//18)+28*(i%18)
def encode(mask,risk):
    # 3^4 local precision states. The low 16 tags remain exact zero masks.
    if not risk:return mask
    check(not(mask & risk),'overlap')
    return 128+sum(3**j*((mask>>j&1)+2*(risk>>j&1))for j in range(4))
def decode(tag,op):
    if op('Lt',tag,16):return tag,0
    check(128<=tag<=208,'precision tag')
    z=op('Sub',tag,128)
    mask=risk=0
    for i in range(4):
        k=op('FloorDiv',z,3)
        r=op('Sub',z,op('Mult',k,3))
        if op('Eq',r,1):mask|=1<<i
        elif op('Eq',r,2):risk|=1<<i
        z=k
    return mask,risk

class Cells:
    def __init__(self,mode):
        self.mode=mode
        self.m=Meter(100000000,sp.initialize())
        self.gap=self.m.op('LShift',1,265)
        self.raw=self.rom=0
        self.c=Counter()
        self.tails=[]
    def record(self,d,values,mask):
        # MirrorLive's original packing allowance still pays for all maxima,
        # bit lengths, exponent tests and temporary fields of a Quartz cell.
        op=self.m.op
        t=d.bit_length()-40
        p=max(0,max(map(abs,values)).bit_length()-39)
        check(310<=t<=321 and p<=329,'scale')
        e=op('Add',op('Sub',p,t),125)
        tail=op('NotEq',mask,15) and op('GtE',e,-1) and op('LtE',e,4)
        z=0
        risk=0
        if not tail:
            for i,v in enumerate(values):
                if op('BitAnd',mask,1<<i):continue
                A=op('LShift',op('abs',v),130)
                # Only one floor division. The normalized quotient below is
                # exactly floor(A/W). Each product here is narrow.
                u=op('FloorDiv',A,d)
                s=op('max',0,op('Sub',op('bit_length',u),12))
                W=op('LShift',d,s)
                q=op('RShift',u,s)
                r=op('Sub',A,op('Mult',q,W))
                check(0<=r<W,'remainder')
                if op('NotEq',r,0) and op('Eq',op('BitAnd',q,1),0):
                    q=op('Add',q,1)
                    r=op('Sub',r,W)
                check(0<=q<=4095 and 0<=s<=126 and (not s or q>=2048),'code')
                loose=(op('Eq',q,0) or op('Eq',op('BitAnd',q,15),8)
                       or op('GtE',op('Add',op('abs',r),self.gap),W))
                if loose:risk|=1<<i
                code=op('Add',op('LShift',s,11),q)
                if op('Lt',v,0):code=op('Add',code,524288)
                z|=code<<(20*i)
        # The projected-mask stream overwrites only byte 27 after preparation.
        return z.to_bytes(10,'little')+bytes([risk,tail])+bytes(15)+bytes([mask])
    def packed(self,base,mode,c,lo,hi):
        check((mode,lo,hi)==('Fold',-1,4),'tail range')
        op=self.m.op
        out=bytearray(15872)
        pending=[]
        for i in range(544):
            at=main_address(i)
            off=header(i)
            check(off+11<=at+28,'in-place')
            mask=base[at+27]
            if op('NotEq',base[at+11],0) and op('NotEq',mask,15):
                out[off+10]=255
                self.tails.append(mask)
                continue
            # A projected exact-zero mask supersedes all provisional slots.
            risk=op('BitAnd',base[at+10],op('Sub',15,mask))
            cell=int.from_bytes(base[at:at+10],'little')
            for j in range(4):
                if op('BitAnd',mask,1<<j):cell&=~(1048575<<(20*j))
            out[off:off+10]=cell.to_bytes(10,'little')
            if op('NotEq',risk,0):pending.append((i,mask,risk))
            else:out[off+10]=mask
        self.c['uncertain_before']=len(pending)
        self.c['lanes_before']=sum(r.bit_count()for i,m,r in pending)
        if pending:self.project(out,pending)
        return out,len(self.tails)
    def project(self,out,pending):
        op=self.m.op
        candidates={}
        if self.mode=='Facet':
            sums=[0,0,0,0]
            self.raw+=14336
            for row in self.rows:
                for j in range(4):sums[j]=op('Add',sums[j],row[j+2])
            for j,t in enumerate(sums):
                # A nonzero dyadic contact requires the total's odd part
                # to be an odd 9-bit integer.
                x=op('abs',t)
                e=op('Sub',op('bit_length',x),9)
                if op('Lt',e,0):continue
                h=op('LShift',1,e)
                if op('NotEq',op('BitAnd',x,op('Sub',op('LShift',h,1),1)),h):continue
                # T = t * 2^119 in compact coordinate units.
                s=op('Add',e,116)
                m=op('LShift',op('RShift',x,e),3)
                w=op('Add',op('LShift',s,11),m)
                if op('Lt',t,0):w=op('Add',w,524288)
                candidates[j]=t,w
        tests={}
        for i,mask,risk in pending:
            for j in candidates:
                if op('BitAnd',risk,1<<j):
                    tests[i]=None
                    break
        glob=0
        if op('Gt',len(tests),3):
            # A common mean at every site implies a common mean on all rays.
            sites=old.combine(self.rows)
            self.global_charge=old.estimate(len(sites))
            self.raw+=20480
            self.c['global_sites']=len(sites)
            for j,(v,code) in candidates.items():
                if all(op('Eq',op('LShift',x[j+1],11),op('Mult',v,x[0]))for _,_,x in sites):
                    glob|=1<<j
            del sites
        hits={}
        for i,mask,risk in pending:
            # Ternary encoding, masks, list cursors and projected-ray metadata.
            for _ in range(16):self.m.tick('Add')
            at=header(i)
            active=glob
            if i in tests and any(op('BitAnd',risk,1<<j)and not op('BitAnd',glob,1<<j) for j in candidates):
                a,b=sp._build.Q[i]
                self.m.tick('rom');self.rom+=2
                ray=self.m.rom_bytes[sp._build.b.PLAN+2*i+1]
                if ray not in hits:
                    # 4097 slots. A zero count marks an empty slot.
                    bins={}
                    self.raw+=14336
                    for _ in range(4097):op('Add',0,0)
                    for x,y,*v in self.rows:
                        t=op('Add',op('Mult',a,x),op('Mult',b,y))
                        z=bins.setdefault(t,[0,0,0,0,0])
                        z[0]=op('Add',z[0],1)
                        for j in candidates:z[j+1]=op('Add',z[j+1],v[j])
                    for _ in range(4097):op('NotEq',0,0)
                    found=0
                    for j,(v,_) in candidates.items():
                        if all(op('Eq',op('LShift',z[j+1],11),op('Mult',v,z[0]))for z in bins.values()):
                            found|=1<<j
                    hits[ray]=found
                    del bins
                active|=hits[ray]
            if op('NotEq',active,0):
                z=int.from_bytes(out[at:at+10],'little')
                for j,(t,w) in candidates.items():
                    if op('BitAnd',op('BitAnd',risk,active),1<<j):
                        z=(z & ~(1048575<<(20*j))) | w<<(20*j)
                        risk&=~(1<<j)
                        self.c['contacts']+=1
                out[at:at+10]=z.to_bytes(10,'little')
            self.c['uncertain_after']+=int(bool(risk))
            self.c['lanes_after']+=risk.bit_count()
            if op('NotEq',risk,0):
                # Upper schedule for the ternary precision tag.
                for j in range(4):
                    for _ in range(2):self.m.tick('BitAnd')
                    for _ in range(2):self.m.tick('Add')
                    self.m.tick('Mult')
                    self.m.tick('LShift')
                self.m.tick('Add')
            out[at+10]=encode(mask,risk)
        self.c['rays']=len(hits)
        self.c['global_ties']=glob.bit_count()
    def mark(self,out,stats):
        # In every long lane the most significant bit repeats the sign.
        # We replace that one bit by sign XOR projected-zero.
        op=self.m.op
        w=stats['width'];per=op('FloorDiv',128,w)
        check(stats['tails']==len(self.tails),'mask length')
        self.c['tail_lanes']=sum(x.bit_count()for x in self.tails)
        for i,mask in enumerate(self.tails):
            at=512*(12+i//per)+4*w*(i%per)
            for j in range(4):
                end=at+w*(j+1)-1
                check(out[end]>>6 in (0,3),'spare sign')
                if op('BitAnd',mask,1<<j):
                    self.m.tick('BitAnd')
                    # A single fixed bit write at wire serialization.
                    out[end]^=128

def prepare(raw,mode='Facet'):
    check(mode in ('Facet','Simple'),'policy')
    c=Cells(mode)
    b=sp._build.b
    alt=view(b,atlas=dict(b.atlas,_record=c.record))
    harness=view(sp,_build=view(sp._build,b=alt))
    staged,meta,c.rows=hy.live.base(raw,harness)
    extend=sp._build.extend
    realm=dict(extend.__globals__,h=view(sp._build.h,pack_base=c.packed))
    data,z=FunctionType(extend.__code__,realm)(c.rows,sp.initialize(),staged,True)
    out=bytearray(data)
    c.mark(out,z)
    global_charge=getattr(c,'global_charge',0)
    details=dict(mirror=meta['credits'],tail=z['extra_estimate'],bits=z['bits'],tails=z['tails'],
         extra=c.m.cost,global_charge=global_charge,events=dict(c.c),maxmul=c.m.maxmul,maxwidth=c.m.maxwidth,
         raw=meta['logical_raw_bytes']+z['extra_raw_bytes']+c.raw,public=meta['rom_bytes']+z['extra_rom_bytes']+c.rom)
    return Plan(bytes(out),sp.initialize(),sha(raw),meta['credits']+z['extra_estimate']+c.m.cost+global_charge,
                details['raw']+details['public'],mode,details)
def pin(t):
    return dict(version='Facet1.0',policy=t.mode,source=t.raw,packet=sha(t.packet),rom=sha(t.rom))
def receive(raw,packet,claim):
    check(type(claim)is dict and type(packet)is bytes,'pin')
    t=prepare(raw,claim['policy'])
    check(pin(t)==claim and packet==t.packet,'binding')
    return t

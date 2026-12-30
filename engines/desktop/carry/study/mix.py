"""One fast record plus three lossless records. Tab32 pays for all query ticks in advance."""
import struct
from sources import need,HERE
import codec
from device import Reader,Bill,raw_bins,list_code,decode_list,charges,field3,scan3,padded,compile_one
from curved import PB,pack,unpack
from rom import enc,dec,slots,BIG,TICKS,common_read,pad,common
from arc_math import sizes,basis,read_weights,generate
KERNEL=compile_one(HERE/'mix_numeric.py')
CTAGS=('Mix','MixU','MixG','MixL','Tab32')
OFF=codec.USED
def make(names):
    out={}
    if set(names)&(set(CTAGS)-{'Tab32'}):
        u=bytearray(generate(13))
        need(not any(u[30000:]),'unused bank')
        bb=codec.tables_body()
        u[30000:30000+len(bb)]=bb
        for n in names:
            if n!='Tab32':out[n]=bytes(u)
    if 'Tab32'in names:out['Tab32']=pad(common())
    return out
def build_bank(bins,buf):
    out=bytearray()
    r=field3(charges(bins)[1])
    for q in TICKS:
        acc=[0]*5
        for k,s in bins:
            t=q*k
            x=common_read(buf,'high',t>>6)
            y=common_read(buf,'low',t&63)
            h=((x*y)>>344)+29
            for j,v in enumerate(s):acc[j]+=h*v
        out.extend(b''.join(enc(x,47)for x in acc)+r+bytes(6))
    need(len(out)==16*512,'bank')
    return bytes(out).ljust(31*512,b'\0')

def strong_cancel(active):
    # Exact first two signed moments. Used only for scheduling at seal time.
    return all(sum(s[j] for k,s in active)==0 and sum(k*s[j] for k,s in active)==0 for j in range(1,5))
def root(t,bins,buf):
    active=[(k,s)for k,s in bins if any(s[1:])]
    n=len(bins);u=len(active)
    r=field3(charges(bins)[1])
    if not u:return padded(bytes(2)+r)
    cancel=strong_cancel(active)
    if n<=8 or (n<=35 and cancel):
        mode=1
        payload=enc(n,2,False)+r+list_code(bins)
    elif u<=4 or (cancel and u<=33):
        mode=3
        c=[0]*14
        price=0
        A,_=read_weights(buf)
        for k,(w,*_)in bins:
            for j,s in enumerate(basis(k,13)):c[j]+=w*s
            price+=w*A[k+128]
        mass=enc(price,4,False)+b''.join(enc(x,j)for x,j in zip(c,sizes(13)[0],strict=True))
        # Key plus four adjacent signed 20-bit fields.
        data=b''.join(code[:2]+code[4:] for code in (list_code([x])for x in active))
        payload=enc(u,2,False)+r+mass+data
    else:
        mode=2
        policy={'Mix':'A','MixU':'U','MixG':'G','MixL':'L'}[t]
        payload=enc(n,2,False)+r+pack(bins,buf,policy,13)
    need(len(payload)<=511,'layout')
    return payload.ljust(511,b'\0')+bytes([mode])
def build(t,raw,m,buf):
    bins=raw_bins(raw)
    if t=='Tab32':return build_bank(bins,buf)
    v=root(t,bins,buf)+codec.histogram(bins)
    return v.ljust(31*512,b'\0')
def nonzeros(data,n):
    for i in range(0,12*n,12):
        k=dec(data[i:i+2])
        u=dec(data[i+2:i+12],False)
        yield k,tuple((((u>>j)&1048575)^524288)-524288 for j in (0,20,40,60))

class Joint(PB):
    def __init__(self,cap,table):
        super().__init__(cap,table)
        exec(codec.KERNEL,self.fn.__dict__)
        exec(KERNEL,self.fn.__dict__)
    def grab(self,kind,t,m):
        if kind=='prefix':
            self.toll(4)
            at=30000+4*t
            return dec(self.rom_bytes[at:at+4],False)
        if kind=='inverse':
            self.toll(9)
            at=30000+4*4096+9*(t-1)
            return dec(self.rom_bytes[at:at+9],False)
        return super().grab(kind,t,m)
class Blend(Reader):
    def decided(self,box,stage,r):
        if self.vote(box,stage,BIG):return True
        nz=self.f.nonempty(r)
        impossible=self.f.exclude(box,self.trace[-1]['words'],nz)
        info=dict(rule='nearest_midpoint_lower_or_subnormal',nonzero=bool(nz),impossible=impossible,cost=self.met.cost)
        self.trace[-1]['negative']=info
        self.negative=info
        if impossible:self.status='IMPOSSIBLE'
        return impossible
    def original(self):
        if self.t=='Tab32':
            # q addresses one of 32 fixed 256-byte fields. No stored verdict.
            i=TICKS.index(self.q)
            record=self.get(1+i//2)
            j=(i%2)*256
            v=tuple(slots(record[j:j+235],[47]*5))
            r=scan3(record[j+235:j+250])
            self.decided(self.f.sealed_box(v,r),'bank',r)
            return
        root=self.get(1)
        n=dec(root[:2],False)
        r=scan3(root[2:17])
        mode=root[511]
        self.met.tick('Compare')
        if mode==0:
            self.vote(self.f.positive_zero(),'zero',1)
            return
        self.met.tick('Compare')
        if mode==1:
            self.high(root[17:],n,r)
            return
        self.met.tick('Compare')
        if mode==2:
            v,e=unpack(root[17:],13)
            box=self.f.projection(self.met.grab,self.q,13,v,e,r)
            if self.decided(box,'projection',r):return
        else:
            need(mode==3,'feed')
            widths=sizes(13)[0]
            end=21+sum(widths)
            v=tuple(slots(root[21:end],widths))
            e=dec(root[17:21],False)
            box=self.f.join(self.met.grab,self.q,e,v,nonzeros(root[end:],n),r[1:])
            if self.decided(box,'split',r):return
        buf=b''.join(self.get(i)for i in (2,3,4))
        # r is the tighter, actually stored set of direct radii from the first record.
        box=self.f.high(self.met.grab,self.f.unpack3(codec.stream(buf),self.met.grab),self.q,r)
        self.decided(box,'packed',r)

def read(t,buf,q,m,tree,cap):
    return Blend(t,buf,q,m,tree,cap,Joint).run()

"""Crest audit, deterministic exact-arithmetic controls only."""
from pathlib import Path
from collections import Counter,namedtuple
from types import SimpleNamespace as NS
from hashlib import sha256
import math,json,sys,functools

HERE=Path(__file__).resolve().parent
ROOT=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else HERE.parent
def sha(b):
    return sha256(b).hexdigest()
def require(ok,tag):
    if not ok:
        raise ArithmeticError(tag)
for line in (HERE/'sources.sha256').read_text().splitlines():
    wanted,rel=line.split()
    require(sha((ROOT/rel).read_bytes())==wanted,rel)
sys.path.insert(0,str(ROOT/'orbit9'))
import powers as power
Meter,Stop=power.Meter,power.Stop

def slice_code(rel,start,end=None,**env):
    src=(ROOT/rel).read_text()
    a=src.index(start)
    b=src.index(end,a) if end else len(src)
    ctx=dict(sha=sha,math=math,need=require,Counter=Counter,namedtuple=namedtuple,
             power=power,Meter=Meter,Stop=Stop,functools=functools)
    ctx.update(env)
    exec(compile(src[a:b],str(ROOT/rel),'exec'),ctx)
    return NS(**{k:v for k,v in ctx.items() if not k.startswith('_')})

old=slice_code('orbit9/reader.py','def unpack(', 'def decode(',RAW=20480,DATA=14336)
spec=slice_code('horizon_fix/spectrum.py','AXIS=')
ck=slice_code('horizon_fix/compact.py','SIZE=',old=old)
sc=slice_code('horizon_fix/scatter.py','UNIT=',PREC=spec.PREC,decode=ck.decode,header=ck.header)
mom=slice_code('horizon_fix/moment.py','RAYS=', 'def direction(')
tensor=slice_code('horizon_fix/tensor.py','LIMIT=','def lanes(',moment=mom)
affine=slice_code('meridian12/affine.py','def normal(',moment=mom,tensor=tensor)
s=slice_code('meridian12/sign12.py','F=96','from affine',moment=mom,compact=ck,old=old,
             Evidence=mom.Evidence,spectrum=spec)
sign=slice_code('meridian12/sign12.py','def issue(', candidates=affine.candidates,**vars(s))
arc=slice_code('meridian12/arc.py','def refine(','def compact_call(',witness=sign,
               reach=NS(scatter=sc),ck=ck)
beam=slice_code('horizon13/beam.py','B=408','def build(')
crest=slice_code('after13/crest.py','S=arc.witness','def make(',arc=arc,ck=ck,beam=beam)

def times(a,b):
    c=Counter()
    for i,x in a.items():
        for j,y in b.items():
            c[i+j]+=x*y
    return c


def fixture(axis,anchor,degree=3,duplicate=False,prior=False):
    poly={0:1}
    for _ in range(degree):
        poly=times(poly,{0:1,1:-1})
    for x,y in [(16,17),(3,4),(1,2),(1,3)]:
        poly=times(poly,{60:x,0:-y})
    data=[]
    for j,c in sorted(poly.items()):
        n=4*((abs(c)+251)//252)
        # Split a midpoint anchor if requested, with an independent signed residual.
        t=c+anchor*n//4
        fields=(n,t,0,0,0) if not duplicate else (n,c,-c,257*n//4+c,-257*n//4-c)
        x,y=j-120,int(j==0)
        data.append((x,y,fields) if axis=='x' else (y,x,fields))
    n=2048-sum(c[0] for _,_,c in data)
    require(n>0 and n%4==0,'padding')
    fields=(n,anchor*n//4,0,0,0) if not duplicate else (n,0,0,257*n//4,-257*n//4)
    if prior:
        data.append((0,8,(4,0,-1,0,0)))
        fields=(n-4,0,1,0,0)
    data.append((0,7,fields))
    raw=bytearray()
    for x,y,row in sorted(data):
        for i in range(row[0]):
            values=[x,y,*(a//row[0]+int(i<a%row[0]) for a in row[1:])]
            require(max(map(abs,values))<=128,'physical')
            raw.extend(sum((v+128)<<(9*j)for j,v in enumerate(values)).to_bytes(7,'little'))
    require(len(raw)==14336,'rows')
    obj=ck.make(bytes(raw).ljust(20480,b'\0'))
    require(obj.n==len(data) and sorted(ck.decode(obj.packet))==sorted(data),'site rebuild')
    return obj

Q=1<<960
M=1<<1140
DEN=(1<<(9*129))*math.factorial(129)
CS=[DEN//(math.factorial(i)<<(9*i)) for i in range(129)]
def ceil(x,y):
    return -(-x//y)

def step(k):
    # Direct degree-128 sum, unlike the tested 96-round integer recurrence.
    v=0
    for t in reversed(CS):
        v=k*v+t
    e=2*abs(k)**129
    return (v-e)*M//DEN,ceil((v+e)*M,DEN)


def powers():
    require(32*32**97*math.factorial(97)+62*Q < 62*32**97*math.factorial(97),'factor bound')
    require(2719**8 < 3000*1000**8 and 8192*101<Q,'exp')
    require(3*4096*3000*101<100*2**26,'power bound')
    maxerr=worst=tests=0
    m=Meter(2_000_000)
    for k in [*range(-16,0),*range(1,17)]:
        a,b=step(k)
        start=m.credits
        (u,v),mask,x=crest.factor(m.op,k)
        require(m.credits-start<=2697,'factor tariff')
        t=(u<<480)+v
        maxerr=max(maxerr,abs(t*M-a*Q),abs(t*M-b*Q))
        l=h=M
        for i in range(256*(16//abs(k))):
            pair=beam.split(m.op,x,480,mask)
            y=beam.mul(m.op,*pair,u,v,480)
            require(y==x*t//Q,'floor')
            x=y
            l,h=l*a//M,ceil(h*b,M)
            worst=max(worst,abs(x*M-l*Q),abs(x*M-h*Q))
            tests+=1
    require(maxerr<2*M and worst<M<<26,'interval')
    return dict(steps=32,powers=tests,maximum_seed_millionths_of_tick=ceil(maxerr*10**6,M),
                maximum_power_ticks_upper=ceil(worst,M),result_bits=m.width,mult=m.mul_width)


def positive(k,degree):
    a,b=step(k)
    x=y=M
    for _ in range(60):
        x,y=x*a//M,ceil(y*b,M)
    sign=-1 if k>0 and degree%2 else 1
    for n,d in [(16,17),(3,4),(1,2),(1,3)]:
        lo,hi=n*x-d*M,n*y-d*M
        require(lo>0 or hi<0,'oracle')
        sign*=1 if lo>0 else -1
    return sign>0


def exact_side(packet,ray,k,pos,anchor,frac,displacement=0,lane=0):
    # Supply controlled boundary references for the sign-consumer interface.
    # These tests never assert that a live reader reached the boundary.
    ref=anchor<<(frac+124)
    m=Meter(600)
    start=[ref+displacement]*4
    old=(11,22,33,44)
    answer,mask,fix=arc.refine(m.op,packet,k*ray[0],k*ray[1],frac,start,old,1<<lane)
    if abs(displacement)>1:
        require(answer==old and not fix and mask==1<<lane,'boundary miss')
        return
    if not anchor:
        target=0 if pos else 32768
    else:
        # Physical midpoint in ticks ±257/4. Neighboring values are ±64 and ±64.5.
        target=16128+int(pos==(anchor>0))+(32768 if anchor<0 else 0)
    require(answer[lane]==target and not mask and len(fix)==1, ('side',k,target,answer))
    require(all(z==old[j] for j,z in enumerate(answer) if j!=lane),'neighbor lane')


def projected():
    results={}
    cases={'x':('x',0),'mid':('y',257),'negative_mid':('x',-257),
           'too_many':('x',0,2),'siblings':('x',0,3,True),'prior':('x',0,3,False,True)}
    for label,args in cases.items():
        obj=fixture(*args)
        axis,anchor=args[:2]
        degree=2 if label=='too_many' else 3
        ev,notes=sign.prepare(obj)
        ray=(1,0) if axis=='x' else (0,1)
        require([t[:4] for t in notes if t[3]=='uncertain']==[[0,*ray,'uncertain']],notes)
        new,stats=crest.extra(obj,ev,notes)
        cap=stats['total']
        require(crest.extra(obj,ev,notes,cap)==(new,stats),'exact')
        prev=list(sign.proofs(ev.seal.packet))
        found=list(sign.proofs(new.packet))
        require(found[:len(prev)]==prev and list(ck.decode(obj.packet))==list(ck.decode(new.packet)),label)
        if label=='prior':
            require(len(prev)==1,'old term retained')
        for limit in (ev.fee,cap-1):
            short,bill=crest.extra(obj,ev,notes,limit)
            require(bill['status']=='spent' and bill['denied'] and bill['total']<=limit and
                    short==ev.seal,('short',label,limit,bill))
        if label=='too_many':
            require(new==ev.seal and not found and stats['radials'][0][3]=='withheld','withhold')
            # Alternative starting signs, tested independently of the reader.
            control=sign.pack(obj,[(0,0,0,*ray,1,(3,6,10))])
        else:
            require(stats['plus']==1 and stats['radials'][0][-1]==[3,6,10],label)
            control=new
        for a,b,mask in ((ray[1],-ray[0],1),(*ray,0)):
            wrong=arc.refine(Meter(600).op,control.packet,a,b,816,
                             [anchor<<940]*4,[1,2,3,4],mask)
            require(wrong==((1,2,3,4),mask,()), 'off direction or no flag')
        checks=0
        for k in [*range(-16,0),*range(1,17)]:
            side=positive(k,degree)
            for f in (105,348,816):
                for delta in (-1,0,1,2):
                    exact_side(control.packet,ray,k,side,anchor,f,delta)
                    checks+=1
        if label=='siblings':
            require(len(found)==1 and not obj.fixed,'missing siblings')
            # Sign flip with an unchanged transition list handles the opposite residual.
            lifted=sign.pack(obj,[(j,n,9 if n else 0,1,0,code,(3,6,10))
                                for j,(n,code) in enumerate([(0,2),(0,-2),(257,2),(-257,-2)])])
            for j,n in enumerate((0,0,257,-257)):
                for k in [*range(-16,0),*range(1,17)]:
                    exact_side(lifted.packet,ray,k,positive(k,3)^(j%2==1),n,816,lane=j)
        results[label]=dict(wire=obj.raw,sites=obj.n,before=prev,after=found,
                       notes=notes,bill=stats,exact_and_short_caps=True,
                       consumer_calls=checks,alternative=label in ('too_many','siblings'))
    return results


def extremes():
    out=[]
    for u,v in ((1,0),(1,-1),(15,-1)):
        sites=[(-128,128,(1024,-131072,131072,0,0)),
               (128,-128,(1024,131072,-131072,0,0))]
        m=Meter(1400000)
        l,h,items,anchors=crest.coefficients(m.op,sites,u,v,[0,1,2,3])
        for k in (-16//(u-v),16//(u-v)):
            ans=crest.signs(m.op,k,l,h,items,[0,1,2,3])
            s=1 if k>0 else -1
            require(ans=={0:s,1:-s,2:0,3:0},'extreme sign')
        out.append(dict(ray=[u,v],span=h-l,width=m.width,mult=m.mul_width))
    return out


def encoding():
    # Controlled tags through the real packet writer, unpacker and arc consumer.
    obj=fixture('x',0)
    n=0
    for u,v in ((1,1),(3,-1),(1,0),(0,1)):
        limit=16//(u+abs(v))
        for direction in (-1,1):
            combinations=range(1<<limit) if u and v else [0,*[1<<j for j in range(limit)],0x8003]
            for mask in combinations:
                moves=tuple(direction*(j+1) for j in range(limit) if mask&(1<<j))
                signs=(2,) if u and v else (-2,-1,1,2)
                for tag in signs:
                    packet=sign.pack(obj,[(0,0,0,u,v,tag,moves)]).packet
                    for i in range(1,limit+1):
                        base=(tag<0)^bool(direction>0 and tag&1)
                        neg=base^bool(sum(abs(c)<=i for c in moves)%2)
                        exact_side(packet,(u,v),direction*i,not neg,0,105)
                        n+=1
    return dict(interface_calls=n,half_masks_at_radius8=512,opposite_copy_checks=128)


def bounds():
    totals=[]
    for h in range(1,17):
        d=256*h
        rays=2*(16//h)
        bins=min(d+1,1024)
        lanes=4
        setup=(8+2*lanes)*1024+15*lanes+4*lanes*bins+10
        per=2706+37*d+15*lanes*bins+17*lanes
        limit=16*6+setup+rays*per+lanes*(8+5*16)
        totals.append(limit)
    require(max(totals)<1400000,'one direction ceiling')
    cost=4097*2+1024*18+512+4096+15872
    require(cost<65536 and 32+(54*1024+5*1024)//8+6*16==15*512, 'storage')
    return dict(one_direction_all_lanes_upper=max(totals),
                compact_scratch_with_second_packet=cost,max_packet_bytes=7680,
                raw_residual_sum_absolute_limit=1<<30,sign_uncertainty_limit=1<<56)


def main():
    return dict(bounds=bounds(),source_inventory=sha((HERE/'sources.sha256').read_bytes()),powers=powers(),
                runs=projected(),extremes=extremes(),encoding=encoding())


if __name__=='__main__':
    print(json.dumps(main(),sort_keys=True,indent=2))

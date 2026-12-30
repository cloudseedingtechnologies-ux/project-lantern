"""Ripple post-draw audit. Pinned source slices, deterministic generated fixtures only."""
from pathlib import Path
from collections import Counter,namedtuple
from types import SimpleNamespace as NS
from struct import Struct
from functools import lru_cache
from hashlib import sha256
import functools,sys,math,json

HERE=Path(__file__).resolve().parent
ROOT=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else HERE.parent
def sha(x):
    return sha256(x).hexdigest()
def require(test,tag):
    if not test:
        raise ArithmeticError(tag)
for line in (HERE/'sources.sha256').read_text().splitlines():
    wanted,rel=line.split()
    require(sha((ROOT/rel).read_bytes())==wanted,rel)
sys.path.insert(0,str(ROOT/'orbit9'))
import powers as power
Meter,Stop=power.Meter,power.Stop
def code(name,start,end=None,**ctx):
    src=(ROOT/name).read_text()
    a=src.index(start)
    b=src.index(end,a) if end else len(src)
    scope=dict(Meter=Meter,Stop=Stop,need=require,sha=sha,power=power,
               namedtuple=namedtuple,functools=functools,lru_cache=lru_cache,
               math=math,Counter=Counter)
    scope.update(ctx)
    exec(compile(src[a:b],str(ROOT/name),'exec'),scope)
    return NS(**{k:v for k,v in scope.items() if not k.startswith('_')})

spec=code('horizon_fix/spectrum.py','AXIS=')
mom=code('horizon_fix/moment.py','RAYS=', 'Budget=')
hy=code('horizon_fix/hybrid.py','def rays()', 'def prefix(',spectrum=spec,
        moment=mom,live=NS(STARTUP=None))
old=NS(signed=lambda x,k: x-(1<<k) if x>>(k-1) else x)
ck=code('horizon_fix/compact.py','SIZE=',old=old)
sc=code('horizon_fix/scatter.py','UNIT=',PREC=spec.PREC,decode=ck.decode,header=ck.header)
sign=code('meridian12/sign12.py','def proofs(', 'from affine', old=old,compact=ck)
reach=NS(spec=spec,scatter=sc)
arc=code('meridian12/arc.py','def refine(', 'def compact_call(',witness=sign,reach=reach,ck=ck)
fast=code('meridian12/fast.py','def charge(', '# Do not modify',sc=sc, Struct=Struct,
          price=power.T['PRICE'],x=NS(need=require))
wave=code('horizon13/wave64.py','B=408',hy=hy)
rip=code('horizon13/ripple.py','CAP=ck.CAP','def make(',ck=ck,sc=sc,arc=arc,
         beam=wave,reach=reach,fast=fast,F=816)

Q,S,U,H=1<<488,1<<816,1<<126,1<<1024
DEN=(1<<(21*109))*math.factorial(109)
CS=[DEN//(math.factorial(k)<<(21*k)) for k in range(109)]
def ceil(x,d):
    return -(-x//d)
def interval(s):
    # Argument s/2^21, then twelve squarings to exp(s/512).
    v=0
    for term in reversed(CS):
        v=v*s+term
    r=2*abs(s)**109
    a,b=(v-r)*H//DEN,ceil((v+r)*H,DEN)
    for _ in range(12):
        a,b=a*a//H,ceil(b*b,H)
    return a,b

def banks():
    raw,desc=wave.build()
    ph=Meter(2000)
    pm=Meter(2000)
    fh=wave.Factors(raw,ph)
    fm=spec.Reader(spec.public(),pm)
    fm.start(348)
    orig=spec.public()[1]
    q,s=[],[]
    for i in range(129):
        z=i if i<64 else (i-96)*64
        j=i+65 if i<64 else i-64
        l,h=interval(z)
        a,b=fh.get(i)
        full=(a<<408)+b
        top=rip.midweight(fm,j)
        old_word=int.from_bytes(orig[j*63:j*63+63],'little')
        for bits,value in [(816,full),(496,old_word),(488,top)]:
            require(value==l>>(1024-bits)==h>>(1024-bits),('floor',i,j,z,bits))
        require(top==old_word>>8==full>>328, 'slice')
        q.append(top)
        s.append(full)
    require((fh.count,fh.size,ph.credits)==(162,13287,648),'high cache')
    require((fm.count,fm.size,pm.credits)==(129,8127,516),'medium cache')
    worst=(0,1)
    err=0
    for z in range(-2048,2049):
        j,i=divmod(z,64)
        l,h=interval(z)
        sub=h*Q*Q-q[i]*q[j+96]*H
        require(0<=l*Q*Q-q[i]*q[j+96]*H<=sub<56*h*Q,('Q488',z))
        if sub*worst[1]>worst[0]*h*Q:
            worst=(sub,h*Q)
            zi=z
        loss=h*S*S-s[i]*s[j+96]*H
        require(0<=l*S*S-s[i]*s[j+96]*H<=loss<57*H*S,('Q816',z))
        if loss>err:
            err=loss
            zj=z
    require(worst[0]<19*worst[1] and err<49*H*S, 'pinned bounds')
    return q,s,dict(wave=sha(raw),Q496=sha(orig),Q488_macro_first=sha(b''.join(
         t.to_bytes(62,'little') for t in q[64:]+q[:64])),verified_per_precision=129,
         scores=4097,Q488_relative_ticks_upper=ceil(*worst),at488=zi,
         Q816_absolute_ticks_upper=ceil(err,H*S),at816=zj,public=desc['public'],
         startup=desc['price'],extra=desc['increment'],startup_bits=desc['width'],
         startup_operand=desc['mult'])

def constants():
    require(2048*interval(-2048)[0] > 37*H,'mass')
    require(65*129 < 2*37*128 and 114*(1<<481)<Q-58,'medium')
    err_d,err_v=2048*115+65,262144*115+65
    err=U*(128*err_d+err_v)
    require(err<1<<152 and 2048*S//55-err_d>1<<821 and
            55*2048*S+err_d<1<<833,'high')
    require(520*(1<<833)*wave.E+404*wave.E**2+4*S<S<<181,'margin')
    e_exact=U*(128*(2048*49+65)+262144*49+65)
    require(e_exact<1<<151 and 40*(1<<482)<Q-21 and
            520*112641*S*e_exact+404*e_exact**2+4*S<S<<177,'source margins')
    high_fixed=101+4+57+29+17+4+648+602
    medium_fixed=101+4+57+17+17+4+516+65*50+96+12+245
    reserves=[]
    for p in range(1,1025):
        reserves.append(7*1024+12*p+4700+(2*p+65 if p<=800 else 0))
    require(max(reserves)<=24576 and high_fixed<=1900 and medium_fixed<=4700,'cap')
    address=4097*2
    aux=512+3072
    mem=dict(high_phased=800*14+address+65*5*2*54+65*103+aux,
             high_drop_index=800*14+65*5*2*54+129*103+aux,
             high_unphased_before_work=800*14+address+65*5*2*54+129*103,
             medium=1024*14+address+65*5*64+129*63+aux)
    require(max(mem[k] for k in ('high_phased','high_drop_index','medium'))<=65536<
            mem['high_unphased_before_work'],'scratch')
    return dict(Q816_d=err_d,Q816_v=err_v,Q816_bound=err,high_fixed=high_fixed,
        medium_fixed=medium_fixed,medium_reserve=max(reserves),
        probe_reserve=max(reserves[:800]),scratch=mem)

def mag(w):
    e,m=divmod(w&32767,128)
    return (m+128)<<(e-1) if e else m
def nearest(x,d):
    a,b=0,0x3f81
    while b-a>1:
        m=(a+b)//2
        if mag(m)*d<=abs(x):a=m
        else:b=m
    step=2*abs(x)-d*(mag(a)+mag(b))
    return a+int(step>0 or (step==0 and a%2))+(32768 if x<0 else 0)

def examples():
    for n in (129,321,322,512,800,801,1024):
        sn=set(range(-2048,2049,64))|set(range(64))
        for s in range(2048,-2049,-1):
            if len(sn)>=n:break
            sn.add(s)
        scores=sorted(sn)
        bins=[]
        for j,z in enumerate(scores):
            if n in (129,321,322,512):
                count=4 if j else 2048-4*(n-1)
                bins.append((z,(count,257*count//4,-259*count//4,-257*count//4,-1 if n==512 and j==0 else 1)))
            else:
                count=2048//n+int(j<2048%n)
                bins.append((z,(count,128*count,-128*count,1,1 if n==1024 and j==0 else -1)))
        yield 'all'+str(n),bins
    for n in (800,801):
        yield 'one'+str(n), [(i-400,(2048//n+int(i<2048%n),1,0,0,0)) for i in range(n)]
    for amp in (1,4,5,12):
        levels=[amp*(-1)**(13-i)*math.comb(13,i) for i in range(14)]
        counts=[ceil(abs(x),128) for x in levels]
        counts[0]+=2048-sum(counts)-64
        bins=[(i,(n,v,-v,v,-v)) for i,(n,v) in enumerate(zip(counts,levels))]
        bins.extend((j*64,(1,0,0,0,0)) for j in range(-32,33) if j)
        yield 'cancel'+str(amp),bins
    yield 'mass',[(i+1025,(n,128*n,-128*n,1,-1)) for i in range(1024)
                  for n in (1 if i<1023 else 1025,)]

def pack(bins):
    raw=bytearray()
    sites=[]
    for score,row in bins:
        x=max(-128,min(128,score//15))
        y=score-15*x
        n=row[0]
        sites.append((x,y,row))
        for i in range(n):
            vals=(x,y,*(v//n+int(i<v%n) for v in row[1:]))
            require(max(map(abs,vals))<=128,'tick range')
            raw.extend(sum((v+128)<<(9*j) for j,v in enumerate(vals)).to_bytes(7,'little'))
    require(len(raw)==14336 and len(set(z for z,_ in bins))==len(bins),'rows')
    raw=bytes(raw).ljust(20480,b'\0')
    return ck.finish(raw,sorted(sites),0,0)

def direct(bins,values,f):
    groups={}
    for z,row in bins:
        j,i=divmod(z,64)
        g=groups.setdefault(j,[0]*5)
        for k,x in enumerate(row):g[k]+=values[i]*x
    return tuple(sum((v[k]*values[j+96])>>f for j,v in groups.items()) for k in range(5))

def truth(bins,q,t,x,fixed):
    lo,hi=[0]*5,[0]*5
    for z,row in bins:
        a,b=interval(z)
        for j,n in enumerate(row):
            lo[j]+=min(a*n,b*n)
            hi[j]+=max(a*n,b*n)
    result=[]
    for j in range(1,5):
        choices=set()
        for y in (lo[j],hi[j]):
            for d in (lo[0],hi[0]):
                require(abs((U<<348)*(y*q[0]-d*q[j]))<d*q[0],'Q488 prejam')
                require(abs((U<<348)*y-d*x[j-1])<2*d,'center')
                require(U*abs(y*t[0]-d*t[j])<wave.E*d,'Q816 radial')
                choices.add(nearest(U*y,d))
        if fixed&(1<<(j-1)):
            row=bins[0][1]
            require(x[j-1]*row[0]==(U<<348)*row[j],'snap')
            choices={nearest(U*row[j],row[0])}
        require(len(choices)==1,('nearest',j,choices))
        result.append(choices.pop())
    def judge(words):
        l=h=0
        for j,w in enumerate(words,1):
            z=mag(w)*(-1 if w>>15 else 1)
            a,b=U*(lo[j]+hi[j]),U*(hi[j]-lo[j])
            c=abs(a-z*(lo[0]+hi[0]))
            e=b+abs(z)*(hi[0]-lo[0])
            l+=100*max(0,c-e)**2-(abs(a)+b)**2
            h+=100*(c+e)**2-max(0,abs(a)-b)**2
        return l,h
    return tuple(result),judge

def runs(q,s):
    out={}
    for name,bins in examples():
        seal=pack(bins)
        axes=[0]+[i+1 for i,n in enumerate(seal.counts) if n]
        m=Meter(60000)
        entry,k=rip.medium(m.op,bins,spec.Reader(spec.public(),m),axes,seal.fixed)
        _,mq,coords,hits,y,w,_,mask=entry
        n=Meter(60000)
        t,hit,blocks=wave.grouped(n.op,bins,wave.Factors(wave.public(),n),axes)
        require(mq==direct(bins,q,488) and t==direct(bins,s,816) and
                hits==hit and k==blocks==len({i//64 for i,_ in bins}),name)
        meter=Meter(800)
        _,y2,w2,_,mask2,_=wave.decide(meter.op,t,hit,seal.fixed)
        require(meter.credits<=602 and m.width<=1001 and m.mul_width<=507 and
                n.width<=842 and n.mul_width<=427,'bounds')
        target,judge=truth(bins,mq,t,coords,seal.fixed)
        r=rip.core(seal,15,1,24576,False)
        require(r==rip.core(seal,15,1,24576,True),'fast')
        require(r==rip.core(seal,15,1,r['credits'],False),'exact')
        require(r['credits']<=r['reserve']<=24576,'cap')
        for cap in (0,r['credits']-1):
            bad=rip.core(seal,15,1,cap,False)
            require(bad['denied'] and bad['decision']=='HOLD' and not bad['words'] and
                    bad['credits']<=cap,'cut')
        for status,words,flags in [(y,w,mask),(y2,w2,mask2),(r['decision'],r['words'],r['uncertain'])]:
            if status=='YES':
                require(judge(words)[1]<=0 and all(u==v or flags&(1<<j)
                         for j,(u,v) in enumerate(zip(words,target))),('answer',name))
            elif status=='IMPOSSIBLE':
                require(judge(target)[0]>0,('strict',name))
            else:require(status=='HOLD','status')
        out[name]=dict(wire=seal.raw,scores=len(bins),macros=k,plan=r['plan'],
             visited=[a[0] for a in r['stages']],price=r['credits'],reserve=r['reserve'],
             fixed=seal.fixed,decision=r['decision'],uncertain=r['uncertain'],given=r['words'],
             nearest_even=target,medium_result=m.width,medium_mul=m.mul_width,
             medium_folded=max(map(int.bit_length,mq)),high_gate=meter.credits,
             exact_and_cut_caps=True,full_fast_equality=True)
    require(out['all321']['plan']==(816,) and out['all322']['plan']==(348,),'65-block switch')
    require(out['one800']['plan']==(816,) and out['one801']['plan']==(348,),'probe threshold')
    require(out['mass']['medium_folded']==512,'512 bit pressure')
    require(out['all1024']['plan']==(348,) and out['all1024']['macros']==65,'largest')
    require(out['all512']['plan']==(348,) and out['all512']['fixed']==7,'fixed control')
    return out

def main():
    q,s,rom=banks()
    return dict(pins=sha((HERE/'sources.sha256').read_bytes()),rom=rom,
                estimates=constants(),cases=runs(q,s))

if __name__=='__main__':
    print(json.dumps(main(),sort_keys=True,indent=2))

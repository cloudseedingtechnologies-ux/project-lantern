"""Regenerate the synthetic positive-normalization proposal from BF16 words alone.
The computation never reads target tables, prior answers, Build 5 or candidate code.
Comparisons to the saved proposal are external to this script. Property guards apply
to this finite one-axis grid only. No hardware or throughput claim.
"""
import hashlib,json,os,struct,sys,zipfile
from pathlib import Path
from functools import lru_cache
from fractions import Fraction as F
def check(x,m):
    if not x:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def save(p,b):
    with p.open('xb') as f:f.write(b)
    check(p.read_bytes()==b,'write readback')
def line(x):return (json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode('ascii')
def formatted(x):return (json.dumps(x,sort_keys=True,indent=2)+'\n').encode('ascii')
def ceil(n,d):return -(-n//d)
def near(n,d):
    q,r=divmod(n,d)
    return q+int(2*r>d or (2*r==d and (q&1)))
def dy(s):return F(2)**s
def quant(v,p=53,upper=False):
    if not v:return F(0)
    check(not upper or v>0,'nonnegative')
    x=abs(v);u=x.numerator.bit_length()-x.denominator.bit_length()
    if dy(u)>x:u-=1
    shift=max(-1022 if p==53 else -126,u)-(p-1)
    r=x/dy(shift);j=(ceil if upper else near)(r.numerator,r.denominator)
    return j*dy(shift)*(-1 if v<0 else 1)
def up(x):return quant(x,upper=True)
def bits(v):
    # Integer packer, including subnormals and either side of a binade break.
    if v==0:return '0000000000000000'
    a=abs(v);power=a.numerator.bit_length()-a.denominator.bit_length()
    if dy(power)>a:power-=1
    base=power+1023
    if base<=0:u=a/dy(-1074)
    else:u=(base<<52)+a/dy(power-52)-(1<<52)
    check(u.denominator==1 and 0<u<(2047<<52),'finite exactly encodable')
    return (int(u)+(int(v<0)<<63)).to_bytes(8,'little').hex()
@lru_cache(None)
def bf(w):
    e=(w>>7)&255;check(e!=255,'non-finite BF16')
    return ((w&127)+128*int(e!=0))*(1<<max(0,e-1))*(-1 if w>>15 else 1)
K=1093
Q=1<<K
def ln2(d):
    # Floors over 34 terms, <1 lost unit per term, plus geometric tail.
    n=34;l=sum(2*d//((2*j+1)*3**(2*j+1)) for j in range(n))
    return l,l+n+ceil(18*d,8*(2*n+1)*3**(2*n+1))
def em(x,d):
    check(0<x<d,'range')
    term_lo=term_hi=bot=top=d
    for i in range(1,26):
        term_lo=(term_lo*x)//(d*i);term_hi=ceil(term_hi*x,d*i)
        if i%2:bot-=term_hi;top-=term_lo
        else:bot+=term_lo;top+=term_hi
        if i==24:hi=top
    check(0<bot<=hi<=d,'Taylor')
    return bot,hi

@lru_cache(None)
def tail(g,precision):
    d=1<<precision;lo,hi=ln2(d);gg=g*d
    check(gg.denominator==1,'dyadic argument')
    a=int(gg);k=a//hi
    check(k==a//lo and precision<k<K,'scale regime')
    x=em(a-k*lo,d)[0];y=em(a-k*hi,d)[1]
    # D*exp(-g) is positive and below one. Denominator thus lies strictly
    # between 131D and 131D+1. The numerator has the modest shift K-k.
    left=F(x<<(K-k),131*d+1);right=F(y<<(K-k),131*d)
    low=left.numerator//left.denominator;high=ceil(right.numerator,right.denominator)
    check(high==low+1,'tail numerator cell unresolved')
    residue=pow(2,K,131)
    def pick(t):
        r=(t-residue)/131;return residue+131*near(r.numerator,r.denominator)
    yy=pick(left);check(pick(right)==yy and 0<yy<1<<64,'nearest legal residue')
    check(yy<=left<=right<=yy+131 or yy-131<=left<=right<=yy,'winner cell')
    return yy,min(low,yy),max(high,yy),k,str(left),str(right)
def tuple4(x,l,h):
    check(0<=l<=x<=h<=Q,'weight field')
    return list(map(str,(x,l,h,max(x-l,h-x))))
def recipe(m,g):
    n=132-m
    if m in (1,2):
        check(g>65535,'tiny tail domain')
        a,b,c=1,0,1
    else:
        check(m==131 and 708<g<=712,'tail profile')
        a,b,c,*_=tail(g,96)
    x,r=divmod(Q-n*a,m)
    check(not r and x>0 and a>0 and x*m+n*a==Q,'normalization')
    lw=(Q-n*c)//m;hw=ceil(Q-n*b,m)
    return dict(m=m,winner=tuple4(x,lw,hw),tail=tuple4(a,b,c),scaled_compatible=m==131)
def pack(key,rec):
    # Recipe IDs are public deterministic tags for these five shapes, not identities.
    m=rec['m'];y,l,h,_=map(int,rec['tail']);x,wl,wh,_=map(int,rec['winner'])
    return struct.pack('<BBHQBBBB',key,m,K,y,y-l,h-y,x-wl,wh-x)
def unpack(blob,key,known_m):
    check(len(blob)==16,'record size')
    t,m,k,y,L,H,U,V=struct.unpack('<BBHQBBBB',blob)
    check(t==key and m==known_m and k==K and y>0,'profile association')
    x,r=divmod(Q-(132-m)*y,m)
    check(not r and x>0,'winner invariant')
    return dict(m=m,winner=tuple4(x,x-U,x+V),tail=tuple4(y,y-L,y+H),scaled_compatible=m==131)
def ingest(b):
    a=struct.unpack('<16960H',b)
    coords=[(j,bf(t)) for j,t in enumerate(a[:64]) if t&32767]
    axes={i%64 for i,t in enumerate(a[64*133:]) if t&32767}
    axis=next(iter(axes)) if axes else (0 if a[0]&32767 else 63)
    check(axis in (0,63) and len(axes)<=1,'one axis')
    dots=[sum(x*bf(a[64*(i+1)+j]) for j,x in coords) for i in range(132)]
    peak=max(dots);m=dots.count(peak)
    check(m in (1,2,131),'winner geometry')
    v=a[64*133+axis::64];y={bf(t) for t,p in zip(v,dots) if p==peak};z={bf(t) for t,p in zip(v,dots) if p<peak}
    check(len(y)==len(z)==1,'equal-value groups')
    a,b=F(y.pop(),1<<133),F(z.pop(),1<<133)
    g=F(min(peak-p for p in dots if p<peak),1<<266)
    if m in (1,2):
        check(abs(a)==abs(b)==1 and g>65535,'unit groups')
        tag='max'+str(m)
    else:
        check(not a,'zero-valued winners')
        tag=str(g.numerator)+'/'+str(g.denominator)
    return axis,tag,m,g,a,b
def plan(i,b,r,profile):
    axis,tag,m,g,a,v=r
    t,lo,hi,rad=map(int,profile['tail']);n=132-m
    center=a+F(n*t,Q)*(v-a)
    h=quant(center);w=up(F(n*rad,Q)*abs(v-a));err=up(abs(center-h));pre=up(w+err)
    modes={}
    for fmt,p in [('FP64',53),('FP32',24),('BF16',8)]:
        z=quant(h,p);o=up(abs(h-z));tot=up(o+pre)
        accept=11*tot<=abs(z) if z else a==v==tot==0
        modes[fmt]=dict(deliver=accept,z=bits(z) if accept else None,output=bits(o),total=bits(tot))
    return dict(index=i,stored=sha(b),profile=tag,axis=axis,h=bits(h),weight=bits(w),arith=bits(err),pre=bits(pre),modes=modes)

def main(old,out):
    q=old/'inputs/LanternInputs-20261227T193738Z-21105ae574e3ef96.zip'
    check(sha(q.read_bytes())=='1d9129571c160baef30e689b7ea9944ced40ca363664f4cc1650e2de78fdea0a','grid')
    with zipfile.ZipFile(q) as z:b=z.read('payload/inputs.dat')
    check(len(b)==20962564 and int.from_bytes(b[:4],'little')==618 and sha(b)=='28d5fe342103d3d2841617ff0396c8736a5c300c6229b290c7df155b71b51167','BF16 input')
    shapes={};records=[];schedule=[];enclosures={}
    for i in range(618):
        src=b[4+i*33920:4+(i+1)*33920];r=ingest(src);axis,tag,m,g,a,v=r
        shape=recipe(m,g)
        check(shapes.setdefault(tag,shape)==shape,'common coefficients')
        if m==131:enclosures[tag]=list(tail(g,96))
        records.append(plan(i,src,r,shape));schedule.append(tag)
    names=sorted(shapes)
    check(len(names)==5,'profiles')
    compact=b''.join(pack(i,shapes[t]) for i,t in enumerate(names))
    ids=bytes(names.index(tag) for tag in schedule)
    expanded={t:unpack(compact[16*i:16*i+16],i,shapes[t]['m']) for i,t in enumerate(names)}
    check(expanded==shapes and len(compact)==80 and len(ids)==618,'round trip')
    controls=[]
    for k in range(5):
        raw=compact[k*16:k*16+16];f=shapes[names[k]]
        for reason,x in [('record length',raw[:-1]),('wrong profile',bytes([k+1])+raw[1:]),
                         ('zero tail',raw[:4]+bytes(8)+raw[12:])]:
            try:unpack(x,k,f['m'])
            except ValueError:controls.append([k,reason]);continue
            raise ValueError('control accepted')
    for key in [t for t in names if '/' in t]:
        try:tail(F(key),80)
        except ValueError:controls.append([key,'80-bit interval inconclusive'])
    out.mkdir(mode=0o700)
    save(out/'recipes.bin',compact);save(out/'selectors.bin',ids)
    save(out/'profiles-1093.json',formatted(dict(bits=K,encoding='uq2304.1093',groups=expanded)))
    save(out/'proposal-1093.jsonl',b''.join(map(line,records)))
    save(out/'recipe-report.json',formatted(dict(names=names,coefficient_bytes=len(compact),index_bytes=len(ids),
       raw_grid=sha(b),enclosures=enclosures,negative_controls=controls,
       scope='Derived solely from the pinned stored BF16 grid. Diagnostic, synthetic. No native proof, custody or speed claim.')))
if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)!=3:raise SystemExit('usage: python3 -IBS from_inputs.py OLD NEW_OUT')
    main(*map(Path,sys.argv[1:]))

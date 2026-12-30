"""Synthetic endpoint, page, binding and price controls. No saved data needed."""
from pathlib import Path
from hashlib import sha256
from fractions import Fraction as F
import sys,struct,json
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H),str(H.parent/'parcels')]
from decode import need,verify,read3,read4,digest,expand,folded,count_states
import parcel,charge
def rows(key,n,x): return struct.pack('<5h',key,*[x]*4)*n
def midpoint(sign):
    a=[1];lo=F(512-119,512)*F(3,4*2048*128);hi=F(512,512-119)*F(4,3*2048*128)
    for j in range(35):
        s=j%14+1
        a=[x-y for x,y in zip([0]*s+a,a+[0]*s)]
        lo*=F(s,512+s);hi*=F(s,512-s)
    need(len(a)==239 and max(map(abs,a))==276 and 0<lo<hi<F(1,1<<240),'side')
    b=bytearray()
    for k,c in enumerate([0]*9+a+[0]*9,-128):
        n=4 if abs(k)==128 else 8
        x,r=divmod(-(257*n//4)+sign*c,n)
        b+=rows(k,n-r,x)+rows(k,r,x+1)
    g=folded(bytes(b))
    need([4*t[1]+257*t[0]for t in g]==[0]*9+[4*sign*c for c in a]+[0]*9,'contact')
    return bytes(b)
def make(counts,x):return b''.join(rows(i,n,x) for i,n in enumerate(counts,-128))
def endpoints():
    s=sha256()
    # First and last ranks for every n from 1 to 70. Representative escape counts.
    for n in [*range(72),72,127,128,255,256,511,512,1023,1024,2047,2048]:
        raw=rows(-128,n,-128)+rows(128,2048-n,128)
        for v in (raw,rows(-128,n,128)+rows(128,2048-n,-128)):
            x,t=parcel.three(v)
            f,r=parcel.assemble(v)
            y,z,m=verify(v,t,f)
            need(x==y and z==r['bits'] and parcel.verify_three(v,t)==folded(v),'endpoint')
            s.update(t);s.update(f)
    return s.hexdigest()
def mutate(b,offset,n,x):
    a=expand(b)
    s=a[:offset]+format(x,f'0{n}b')+a[offset+n:]
    need(len(s)==len(a) and a!=s,'mutation')
    return int(s,2).to_bytes(len(b),'big')
def reject(fn,*args):
    try:fn(*args)
    except ValueError:return
    raise ValueError('accepted invalid input',fn)
def audit():
    pins={p.name:digest(p.read_bytes()) for p in [Path(parcel.__file__),Path(charge.__file__)]}
    tcounts=[71,9]+[12]*73+[6]*182
    a=make(tcounts,1);b=midpoint(1)
    assays={}
    for name,v in [('three',a),('four',b),('other',midpoint(-1)),('zero',make(tcounts,0))]:
        x,t=parcel.three(v)
        f,r=parcel.assemble(v)
        y,z,m=verify(v,t,f)
        need(x==y and z==r['bits'] and parcel.verify_three(v,t)==folded(v),'length')
        need(charge.extra(f)==(m['seal_extra_upper'],m['increment']),'fee')
        c=parcel.Four(v,f)
        records=[]
        for q in (-1,1):
            val=c.ask(q)
            d=charge.charged(f,q)
            if name in ('four','other'):
                expect=0xbf00 if ((q>0)==(name=='four')) else 0xbf01
                need(d['stage']=='refined' and d['credits']==24318,'near ceiling')
                need(z==16178 and m['increment']==768,'length and price')
            else:expect=0x3c00 if name=='three' else 0
            need(d['outcome']==val.outcome=='YES' and d['words']==val.words==(expect,)*4,'words')
            cost=d['credits']
            need(charge.charged(f,q,cost)==d,'exact')
            for lim in (0,cost-1):
                w=charge.charged(f,q,lim)
                need(w['outcome']=='HOLD' and not w['words'] and w['denied'] and w['credits']<=lim,'cap')
            records.append(dict(q=q,word=f'{expect:04x}',stage=d['stage'],credits=cost))
        assays[name]=dict(three=x,four=z,extra=m['increment'],three_sha=digest(t),four_sha=digest(f),raw=digest(v),queries=records)
    n,t=parcel.three(a)
    f,info=parcel.assemble(b)
    need(n==12243,'Three maximum')
    bad3={'short':t[:-1],'extra':t+b'\0','unused':mutate(t,0,99,2**99-1),
          'tiny_escape':mutate(t,8,12,70),'large_escape':mutate(t,8,12,2049),
          'field':mutate(t,20,20,1<<19),'tail':mutate(t,n,1,1),'last':mutate(t,12287,1,1)}
    for wrong in bad3.values():
        reject(read3,wrong);reject(parcel.verify_three,a,wrong)
    bad4={'short':f[:-1],'extra':f+b'\0','page':mutate(f,0,8,163),
          'mode':mutate(f,0,8,148),'mask':mutate(f,12,4,15),'prop':mutate(f,8,4,15),
          'top':mutate(f,16,1,0),'count':mutate(f,17,7,127),
          'target':mutate(f,32,7,3),'width':mutate(f,1796,4,14),
          'leading':mutate(f,1800,3,3),'overcount':mutate(f,1800,3,5),
          'sign':mutate(f,1803,11,1024),'tail':mutate(f,16178,1,1),
          'unused':mutate(f,16384,1,1),'last':mutate(f,len(f)*8-1,1,1)}
    for wrong in bad4.values():
        reject(read4,wrong);reject(parcel.Four,b,wrong)
    # A self-consistent packet for other values must fail binding to this original.
    t2=parcel.three(make(tcounts,-1))[1]
    f2=parcel.assemble(midpoint(-1))[0]
    read3(t2);read4(f2)
    reject(parcel.verify_three,a,t2);reject(parcel.Four,b,f2)
    # Group encoding deliberately ignores physical row order.
    raw=a[10:]+a[:10]
    need(raw!=a and parcel.verify_three(raw,t)==folded(a),'group equivalence')
    parcel.Four(raw,parcel.assemble(a)[0])
    return dict(status='PASS',source=pins,capacity=count_states(),controls=assays,invalid_three=sorted(bad3),
                invalid_four=sorted(bad4),valid_but_misbound=2,endpoint_digest=endpoints())
if __name__=='__main__':print(json.dumps(audit(),indent=2,sort_keys=True))

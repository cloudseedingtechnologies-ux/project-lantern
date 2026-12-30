"""Independent near-line arithmetic study. Synthetic inputs only. No reader imports."""
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations, product
import json
from math import factorial, comb, gcd
from struct import pack, unpack

Q=1<<344
C=1<<126
L=1<<400
K=159
M=2048
B=512**K*factorial(K)
SPLIT=(K+1)*512

def need(ok,why):
    if not ok:raise ValueError(why)

@lru_cache(None)
def exact(t):
    """Rigorous rational enclosure of 2^400 exp(t/512), monotone Taylor tail."""
    need(abs(t)<=4096,'exponent')
    x=abs(t)
    v,p=1,1
    for j in range(1,K+1):
        p*=x
        v=v*j*512+p
    low=v*SPLIT
    high=low+2*p*x
    den=B*SPLIT
    if t<0:
        return L*den//high,-(-L*den//low)
    return L*low//den,-(-L*high//den)

@lru_cache(None)
def floor344(t):
    l,h=exact(t)
    need(l>>56==h>>56,'uncertain floor')
    return l>>56

@lru_cache(None)
def weight(t):
    need(-2048<=t<=2048,'weight range')
    total=Q
    if t<0:
        t+=2048
        total=floor344(-2048)
    while t:
        bit=t&-t
        total=total*floor344(bit)//Q
        t-=bit
    return total

def shift(delta):
    a,b=divmod(delta,2)
    return weight(a)*weight(a+b)//Q

def loss(fn,n,bound):
    worst=runner=lower=-1
    arg=None
    for t in range(-n,n+1):
        v=fn(t)
        l,h=exact(t)
        need(0<=v*(L//Q)<=l and h-v*(L//Q)<bound*(L//Q),'loss')
        gap=h-v*(L//Q)
        if worst<gap:
            runner,worst,arg,lower=worst,gap,t,l-v*(L//Q)
        else:runner=max(runner,gap)
    need(lower>runner,'unique maximal loss')
    return dict(ticks=2*n+1,worst_at=arg,upper_ceiling=-(-worst//(L//Q)))

def radii(power):
    sw=1265
    unit=sw if power==192 else 3025*sw+55*(110*sw+1)
    center=M*unit+int(power==178)
    radius=1<<(22 if power==192 else 36)
    need(center<radius,'mass radius')
    return center,radius

def gap(power,m):
    center,radius=radii(power)
    Dmin=F(M*Q,55)
    a=(center+radius)/Dmin
    b=(2*C*128*a)/m
    need(a< F(1,100) and b<F(1,100),'positivity')
    bound=3*a+F(11,10)*b+1/(Dmin*m)
    return bound

def proof():
    need(exact(2048)[1]<55*L,'exp(4) strict upper')
    need(exact(-2048)[0]*55>L,'exp(-4) strict lower')
    ED=56*2048*(1<<110)+1
    need((1<<349)+ED<F(2048*Q,55) and 2048*55*Q+ED<1<<361,'base drops')
    need(2048*55*Q<1<<361,'mass store')
    EN=56*262144*(1<<110)+1
    need((1<<240)+EN+(1<<29)<1<<241,'screened numerator')
    need((1<<241)+4*128*55*Q<1<<359,'exception temporary')
    need(55*Q<1<<350 and 3025*Q<1<<356,'weights')
    need(55*M*Q*Q<1<<705 and 55*M*128*Q*Q<1<<712,'products')
    need(68850+13*44<=69649 and 112+184*2+4+4*7==512,'physical storage')
    out={}
    for k in (192,178):
        c,r=radii(k)
        rough=gap(k,F(1,4))
        tight=gap(k,F(9,10))
        need(rough<F(1,9)-F(1,10),'bootstrap')
        need(tight< F(1,1<<k),'tight margin')
        out[k]=dict(mass_center_bound=c,mass_radius=r,
                    value_center_bound=128*c,value_radius=128*r,
                    fraction_of_gap_ppm_rounded_up=-(-(tight*(1<<k)*10**6)//1))
    return out

def dot(q,p):
    return q[0]*p[0]+q[1]*p[1]

def difference(q,r):
    return q[0]-r[0],q[1]-r[1]

def valid(q):
    return 0<abs(q[0])+abs(q[1])<=16

def lines(rows):
    """Try at most fifteen key pairs and six singletons. Duplicates count."""
    hist=Counter(row[:2] for row in rows)
    first=list(hist)[:6]
    found={}
    for u,v in combinations(first,2):
        a,b=v[1]-u[1],u[0]-v[0]
        d=gcd(a,b)*(1 if (a,b)>(0,0) else -1)
        normal=a//d,b//d
        off=dot(normal,u)
        outside={x for x in hist if dot(normal,x)!=off}
        if sum(hist[x] for x in outside)<=4:
            found[normal,off]=(u,tuple(i for i,r in enumerate(rows)if r[:2] in outside))
    if len(hist)<=5:
        for u in first:
            if len(rows)-hist[u]<=4:
                found[None,u]=(u,tuple(i for i,r in enumerate(rows)if r[:2]!=u))
    return found

def direction_cover(rows,candidates):
    for n in product(range(-4,5),repeat=2):
        if n==(0,0):continue
        direct=max(Counter(dot(n,p)for p in rows).values())>=len(rows)-4
        cert=any(a is None or a[0]*n[1]==a[1]*n[0] for a,_ in candidates)
        need(direct==cert,'line coverage')

def geometric():
    def run(points):
        rows=tuple((x,y,0,0,0,0)for x,y in points)
        f=lines(rows)
        direction_cover(rows,f)
        return len(f)
    first_four=[(-2,3),(3,-5),(1,2),(-1,-4)]
    last=[(x,11) for x in range(8)]
    worst=run(first_four+last+[last[0]]*(M-12))
    both=run([(0,0)]*2040+[(k,0)for k in range(1,5)]+[(0,k)for k in range(1,5)])
    sparse=run([(0,0)]*2044+[(k,k*k) for k in range(1,5)])
    single=run([(2,-3)]*2048)
    none=run([(0,0)]*700+[(1,0)]*700+[(0,1)]*648)
    need((worst,both,sparse,single,none)==(1,2,5,1,0),'geometry controls')
    return dict(first_four_off_line=worst,two_line_families=both,
                sparse_including_singleton=sparse,single_point=single,no_line=none,
                direction_checks=5*80)

def tot(rows,q,w=weight):
    need(valid(q),'query')
    ans=[0]*5
    for r in rows:
        u=w(dot(q,r))
        for j,v in enumerate((1,*r[2:])):ans[j]+=v*u
    return tuple(ans)

def screen(rows,q):
    nums=[0]*5
    for x,y,*v in rows:
        a,b=q[0]*x,q[1]*y
        z=(floor344(a)>>110)*(floor344(b)>>110)
        for j,t in enumerate((1,*v)):nums[j]+=z*t
    D,*N=[t>>124 for t in nums]
    d=D.bit_length()-40
    p=max(0,max(map(abs,N)).bit_length()-39)
    return p-d+125

def packet(rows,queries,anchor,drop):
    need(len(rows)==2048 and len(queries)==2,'packet')
    need(len(set(drop))==len(drop)<=4 and anchor in {r[:2]for i,r in enumerate(rows)if i not in drop},'inlier anchor')
    data=bytearray()
    for q in queries:
        need(-2<=screen(rows,q)<=5,'unscreened representative')
        d,*n=tot(rows,q)
        data+=d.to_bytes(46,'little')
        for v in n:data+=v.to_bytes(32,'little',signed=True)
        data+=pack('<hhhhxx',*q,*anchor)
    data+=bytes([len(drop),0,0,0])
    for i in drop:
        need(all(-128<=z<=128 for z in rows[i]),'signed 9-bit domain')
        raw=sum((z%512)<<(9*j) for j,z in enumerate(rows[i]))
        data+=raw.to_bytes(7,'little')
    data+=bytes(7*(4-len(drop)))
    need(len(data)==400,'400 bytes')
    return bytes(data)

def decode(data,slot):
    a=slot*184
    fields=[int.from_bytes(data[a:a+46],'little')]
    for j in range(a+46,a+174,32):
        fields.append(int.from_bytes(data[j:j+32],'little',signed=True))
    x,y,s,t=unpack('<hhhh',data[a+174:a+182])
    need(data[a+182:a+184]==bytes(2),'record pad')
    m=data[368]
    need(m<=4 and data[369:372]==bytes(3) and not any(data[372+7*m:]),'exception header')
    rows=[]
    for i in range(m):
        z=int.from_bytes(data[372+i*7:379+i*7],'little')
        row=[]
        for _ in range(6):
            z,r=divmod(z,512)
            v=r-512 if r>=256 else r
            need(-128<=v<=128,'row range')
            row.append(v)
        need(z==0,'row pad')
        rows.append(tuple(row))
    return tuple(fields),(x,y),(s,t),tuple(rows)

def specimen(sign,exceptions=True):
    # Two equal projected multisets for k=14 and k=15. Their horizontal
    # coordinates swap after moving between those representatives.
    rows=[]
    if exceptions:
        for x,y,polarity in [(95,128,1),(124,126,1),(109,127,-1),(110,127,-1)]:
            t=128*polarity
            rows.extend([(sign*x,sign*y,t,-t,t,-t)]*2)
    for j in range(14):
        z=4*comb(13,j)*(-1)**j
        while z:
            v=max(-128,min(128,z))
            rows.append((j,127*sign,v,-v,0,v))
            z-=v
    rows.extend([(25,127*sign,0,0,0,0)]*(2048-len(rows)))
    return tuple(rows)

def correct(data,slot,q):
    stored,q0,anchor,out=decode(data,slot)
    d=dot(difference(q,q0),anchor)
    h=shift(d) if d else Q
    old,new=tot(out,q0),tot(out,q)
    inside=tuple(t-w for t,w in zip(stored,old,strict=True))
    scaled=tuple((h*t)//Q for t in inside)
    answer=tuple(t+w for t,w in zip(scaled,new,strict=True))
    return answer,inside,d,h

def direct(rows,drop,q0,q,d,h):
    # Independent identity. Contract every row at q0 or q and take only
    # one signed floor after accumulating all scaled and unscaled terms.
    z=[0]*5
    lo=[0]*5
    hi=[0]*5
    signed=False
    for i,r in enumerate(rows):
        t=dot(q,r)
        if i in drop:
            u=weight(t)*Q
        else:
            need(t==dot(q0,r)+d,'uncertified inlier')
            u=weight(t-d)*h
        l,b=exact(t)
        for j,v in enumerate((1,*r[2:])):
            z[j]+=u*v
            lo[j]+=min(v*l,v*b)
            hi[j]+=max(v*l,v*b)
    ans=[]
    for j,t in enumerate(z):
        v,rem=divmod(t,Q)
        signed|=(t<0 and rem!=0)
        r=(1<<(36 if d else 22))*(128 if j else 1)
        need((v-r)*(L//Q)<=lo[j]<=hi[j]<=(v+r)*(L//Q),'containment')
        ans.append(v)
    return tuple(ans),signed

def fixture(rows,queries,targets):
    ((anchor,drop),)=lines(rows).values()
    data=packet(rows,queries,anchor,drop)
    logs=[]
    for i,q0 in enumerate(queries):
        stored,query,p,exceptions=decode(data,i)
        need((stored,query,p,exceptions)==(tot(rows,q0),q0,anchor,tuple(rows[j]for j in drop)),'round trip')
        for q in targets:
            ans,inside,d,h=correct(data,i,q)
            actual,signed=direct(rows,drop,q0,q,d,h)
            need(ans==actual,'integer identity')
            naive=tuple(x*h//Q for x in stored)
            db=1<<(36 if d else 22)
            miss=any(abs(a-b)>2*db*(128 if j else 1)for j,(a,b) in enumerate(zip(ans,naive,strict=True)))
            logs.append(dict(q0=q0,q=q,delta=d,exceptions=len(drop),screen=screen(rows,q0),
                             stored_N_bits=max(map(abs,stored[1:])).bit_length(),
                             inlier_N_bits=max(map(abs,inside[1:])).bit_length(),
                             negative_nonintegral_floor=signed,naive_disjoint=miss))
    return logs

def displaced():
    # Moving a single mass-only row leaves both representative records intact.
    # The shared exception list alone records the change in this tail.
    reps=((1,0),(-1,0))
    q=(1,15)
    a=tuple((x,0,*v)for x,y,*v in specimen(1,False))
    b=a[:-1]+((a[-1][0],1,0,0,0,0),)
    packets=[]
    answers=[]
    for rows in (a,b):
        ((anchor,drop),)=lines(rows).values()
        data=packet(rows,reps,anchor,drop)
        packets.append(data)
        ans,inside,d,h=correct(data,0,q)
        need(d==0 and ans==direct(rows,drop,reps[0],q,d,h)[0],'mass-only correction')
        answers.append(ans)
    need(packets[0][:368]==packets[1][:368] and packets[0]!=packets[1],'shared list needed')
    need(answers[0][1:]==answers[1][1:],'moving mass-only changed numerators')
    delta=answers[1][0]-answers[0][0]
    need(delta==weight(40)-weight(25)>2**23,'disjoint mass intervals')
    for count in range(2,5):
        rows=b[:-count]+(b[-1],)*count
        ((anchor,drop),)=lines(rows).values()
        data=packet(rows,reps,anchor,drop)
        ans,_,d,h=correct(data,0,q)
        need(len(drop)==count and ans==direct(rows,drop,reps[0],q,d,h)[0],'duplicate rows')
        need(ans[0]-answers[0][0]==count*delta,'lost multiplicity')
    rows=specimen(1)
    other=(1,0)
    many=max(map(abs,tot(rows,other)[1:])).bit_length()
    need(many>255 and -2<=screen(rows,(1,15))<=5,'independent fit needed')
    return dict(mass_only_delta_bits=delta.bit_length(),same_representative_bytes=368,
                mass_intervals_disjoint=True,counts_checked=[0,1,2,3,4],unscreened_neighbor_bits=many)

if __name__=='__main__':
    representative=((1,15),(1,14))
    logs=fixture(specimen(1),representative,(*representative,(1,0),(1,-15)))
    logs+=fixture(specimen(-1),representative,(*representative,(1,-15)))
    logs+=fixture(specimen(1,False),representative,((1,15),(1,1)))
    need(any(x['naive_disjoint']for x in logs),'correction required')
    need(any(x['negative_nonintegral_floor']for x in logs),'negative floor')
    need(max(x['inlier_N_bits']for x in logs)==359,'wide temporary')
    print(json.dumps(dict(margins=proof(),weights=loss(weight,2048,1265),
                          factors=loss(shift,4096,110*1265+1),geometry=geometric(),
                          controls=logs,limitations=displaced()),sort_keys=True,indent=2))

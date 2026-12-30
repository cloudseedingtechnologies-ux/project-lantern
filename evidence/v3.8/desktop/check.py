"""Evaluate every Orbit Switch row from the planar wire, independently."""
import json,lzma,hashlib,sys
from collections import Counter,defaultdict
from fractions import Fraction
from pathlib import Path
from math import factorial
def need(ok,*a):
    if not ok:raise ValueError(a)
def grid(u):
    neg=u>=32768
    e,m=divmod(u&32767,128)
    need(0<=u<65536 and e!=255)
    v=(128+m)<<(e-1) if e else m
    return -v if neg else v
B=1024
Q=1<<B
K=1<<126
def weights():
    # Bound exp(1/512) by its Taylor sum plus twice the next term.
    s=sum(Fraction(1,(512**i)*factorial(i)) for i in range(112))
    a=int(Q*s)
    b=int(Q*(s+Fraction(2,512**112*factorial(112))))+1
    L=[Q];U=[Q]
    for j in range(4096):
        L.append(L[-1]*a>>B)
        U.append((U[-1]*b+Q-1)>>B)
    return L,max(u-l for l,u in zip(L,U))
W,E=weights()
def unpack(w):
    need(len(w)==20480 and not any(w[14336:]))
    pairs={}
    for i in range(0,14336,7):
        u=int.from_bytes(w[i:i+7],'little')
        x,y,*r=[((u>>(9*j))&511)-128 for j in range(6)]
        need(u>>54==0 and max(x,y,*r)<=128)
        v=pairs.setdefault((x,y),[0]*5)
        v[0]+=1
        for q in range(4):v[1+q]+=r[q]
    return [(x,y,*r)for (x,y),r in pairs.items()]
def run():
    ar=json.loads(lzma.decompress(Path(__file__).with_name('switch.xz').read_bytes()))
    counts=defaultdict(Counter); seen=set();opp=defaultdict(set);rows=[]; failures=[]
    for panel,name,raw,hx,qs in ar:
        wire=bytes.fromhex(hx)
        need(hashlib.sha256(wire).hexdigest()==raw)
        pairs=unpack(wire)
        for a,b,status,z0,near in qs:
            key=(raw,a,b)
            need(key not in seen and 0<abs(a)+abs(b)<=16)
            seen.add(key)
            c=counts[panel]
            g={}
            for x,y,n,i,j,k,l in pairs:
                t=2048+a*x+b*y
                if t not in g:g[t]=[n,i,j,k,l]
                else:
                    v=g[t];v[0]+=n;v[1]+=i;v[2]+=j;v[3]+=k;v[4]+=l
            d=p=q=r=s=0
            for t,(n,i,j,k,l) in g.items():
                w=W[t];d+=w*n;p+=w*i;q+=w*j;r+=w*k;s+=w*l
            need(d>0)
            zs=[int(v,16)for v in near.split()]
            need(len(zs)==4 and status in ('YES','IMPOSSIBLE'))
            lnum=unum=lden=uden=0
            for i,(v,u) in enumerate(zip((p,q,r,s),zs),1):
                # Scaled exact y = numerator/denominator in BF16 min-subnormal units.
                v*=K
                ev=2048*128*E*K
                ed=2048*E
                def sign(t,m):
                    x=t*v-m*d
                    rad=t*ev+abs(m)*ed
                    if abs(x)>rad:return 1 if x>0 else -1
                    need(all(t*k[i]*K==m*k[0]for k in g.values()),'unresolved sign',panel,name,a,b,i,t,m)
                    return 0
                uu=u&32767
                need(uu<=16256) # abs y <= 1
                mag=grid(uu);w=grid(u)
                sg=sign(1,0)
                need((u>=32768)==(sg<0),'sign',panel,name,a,b,i)
                if not sg:
                    need(uu==0)
                    c['zero']+=1;ev=0;v=0
                else:
                    for adj in ([1]if not uu else [uu-1,uu+1]):
                        m=(mag+grid(adj))*(1 if sg>0 else -1)
                        diff=sg*sign(2,m)
                        need(diff==0 and u%2==0 or diff*(uu-adj)>0,'nearest',key,i)
                        if not diff:c['tie']+=1
                # Test a known nearest vector in the exact relative geometry.
                # Zero times interval coefficients incurs no rounding uncertainty.
                def sqbounds(x,rad):return max(0,abs(x)-rad)**2,(abs(x)+rad)**2
                lo,hi=sqbounds(v-d*w,ev+abs(w)*ed);lnum+=lo;unum+=hi
                lo,hi=sqbounds(v,ev);lden+=lo;uden+=hi
            ok=100*unum<=lden
            need(ok or 100*lnum>uden,'threshold',key)
            need(ok==(status=='YES'),'decision',key)
            if ok:
                delivered=[int(v,16)for v in z0.split()]
                need(len(delivered)==4 and list(map(grid,delivered))==list(map(grid,zs)),'value',key)
                if delivered!=zs:
                    c['signed_word_difference']+=1;failures.append([panel,raw,a,b,z0,near])
            else:need(z0=='')
            c[status]+=1
            opp[near].add(status)
            if panel in ('ofresh','oext'):
                rows.append([panel,raw,a,b,status,near,z0])
    need(len(seen)==62651)
    print(json.dumps(dict(requests=len(seen),weight_width_bits=E.bit_length(),fraction_bits=B,
        counts=counts,opposed_tuples=sum(len(s)==2 for s in opp.values()),signed_differences=failures,
        binding=hashlib.sha256(json.dumps(rows).encode()).hexdigest()),indent=2,sort_keys=True))
if __name__=='__main__':run()

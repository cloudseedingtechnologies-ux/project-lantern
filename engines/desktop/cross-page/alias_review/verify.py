"""Independent reconstruction from two original raw wires, standard library only.

No packet, saved result, candidate module, or reference implementation is read.
Running this module writes JSON to stdout. All transformed wires and packets
are produced in memory. Input row ordinals and byte offsets are zero-based.
"""
from collections import Counter,defaultdict
from hashlib import sha256
import json
from math import comb,factorial
import os
from pathlib import Path
import sys
import time


HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/"bank_boundary"
PIN={"lower":"18629f085d5024a552da82045736b7375b0e32bf5ed24b2684a02e5a0fb44656",
     "upper":"1d7375fe6393fdc28dcd3116c33516a12ef48d079ac0a634e651c835708746e3"}
ALL=tuple((a,b)for a in range(-16,17)for b in range(-16,17)if 0<abs(a)+abs(b)<=16)
AXIS=sorted({x*a for a in range(-16,17)for x in range(-128,129)})
BITS=640
B=1<<BITS
C=1<<126
UNITS=10**120
CHECKS=Counter()


def need(label,value):
    if not value:
        raise ArithmeticError(label)
    CHECKS[label]+=1


def digest(data):
    return sha256(data).hexdigest()


def read_wire(name):
    raw=(SOURCE/(name+".bin")).read_bytes()
    need("input_hash",digest(raw)==PIN[name])
    need("input_layout",len(raw)==20480 and not any(raw[14336:]))
    original=[]
    for j in range(2048):
        p=int.from_bytes(raw[7*j:7*j+7],"little")
        r=tuple((p//(512**k))%512-128 for k in range(6))
        need("raw_valid",p<1<<54 and all(-128<=t<=128 for t in r))
        original.append(r)
    first=next(i for i,t in enumerate(original)if not any(t[2:]))
    rows=tuple((x,int(i==first),*v) for i,(x,y,*v) in enumerate(original))
    need("zero_row_only",sum(y for x,y,*v in rows)==1 and not any(rows[first][2:]))
    need("noncollinear",len({x for x,y,*v in rows if y==0})>=2)
    edited=bytearray()
    for i,row in enumerate(rows):
        p=sum((v+128)<<(9*j) for j,v in enumerate(row))
        old=int.from_bytes(raw[7*i:7*i+7],"little")
        need("only_y_changes",((p^old)&~(511<<9))==0)
        edited.extend(p.to_bytes(7,"little"))
    edited.extend(bytes(6144))
    info=dict(original_sha256=digest(raw),transformed_sha256=digest(edited),
              first_zero_row=first,original_zero_key=original[first][:2],
              new_zero_key=rows[first][:2],distinct_keys=len(set(r[:2]for r in rows)),
              changed_y=sum(r[1]!=s[1] for r,s in zip(rows,original)))
    return rows,bytes(edited),info


def root():
    # Exact rational Taylor polynomial at 1/512 with geometric tail.
    # At degree j the denominator is 512^j*j!, and the new last term
    # has numerator one when expressed over that denominator.
    n=d=1
    for j in range(1,97):
        n=n*(512*j)+1
        d*=512*j
    need("rational_root_denominator",d==512**96*factorial(96))
    lo=B*n//d
    # Tail is strictly less than twice the first omitted term.
    hi=-((-B*(n*512*97+2))//(d*512*97))
    need("rational_root_width",lo>B and hi-lo==1)
    return lo,hi


def direct_axis(t):
    # Independent directed Taylor bounds evaluating each t/512 directly.
    # E^4 at degree 128 has tail <= 2*4^129/129! < 2^-336.
    R=1<<336
    lo=hi=R
    for j in range(128,0,-1):
        k=512*j
        lo=R+lo*abs(t)//k
        hi=R-((-hi*abs(t))//k)
    hi+=int(t!=0)
    if t<0:
        lo,hi=R*R//hi,-((-R*R)//lo)
    need("independent_floor",lo>>102==hi>>102)
    return lo>>102


def weights(z):
    need("axis_count",len(AXIS)==1913 and len(ALL)==544)
    need("Taylor_tail",2*4**129*(1<<336)<factorial(129))
    xl,xh=z
    lo=hi=B
    W={}
    for t in range(2049):
        need("floor_resolved",lo>>(BITS-234)==hi>>(BITS-234))
        W[t]=lo>>(BITS-234)
        if t:
            a=B*B//hi
            b=-((-B*B)//lo)
            need("reciprocal_resolved",a>>(BITS-234)==b>>(BITS-234))
            W[-t]=a>>(BITS-234)
        lo=lo*xl//B
        hi=-((-hi*xh)//B)
    for k in AXIS:
        need("two_floor_methods",W[k]==direct_axis(k))
    return W


def truth(rows,z):
    # At q=(1,0) all four projected polynomials equal 4 X^-55 (X-1)^13.
    # Clear the common factor X^-128. Evaluate the positive expression
    # and the count polynomial monotonically on the enclosure of X.
    counts=Counter()
    sums=[Counter()for _ in range(4)]
    for x,y,*v in rows:
        counts[x]+=1
        for col,a in zip(sums,v):
            col[x]+=a
    for col in sums:
        for x in range(-128,129):
            coeff=4*(-1)**(13-(x+55))*comb(13,x+55) if -55<=x<=-42 else 0
            need("signed_polynomial",col[x]==coeff)
    def rational_pair(X):
        # Both numerators returned on the common denominator B^256.
        D=0
        for x in range(128,-129,-1):
            D=D*X+(counts[x]<<((128-x)*BITS))
        N=4*X**73*(X-B)**13 << (170*BITS)
        return D,N
    dl,nl=rational_pair(z[0])
    dh,nh=rational_pair(z[1])
    need("positive_root_interval",0<dl<dh and 0<nl<nh)
    need("least_subnormal_nearest",2*C*nl>dh and C*nh<dl)
    # Every coordinate lies strictly between 1/2 and 1 minimum unit.
    # Therefore the all-ones vector is uniquely nearest and eta=D/(CN)-1.
    lo=(10*dl-11*C*nh)*UNITS//(10*C*nh)
    hi=-((-(10*dh-11*C*nl)*UNITS)//(10*C*nl))
    need("directed_eta",hi-lo==1 and hi*lo>0)
    # Cross-check the inclusive relative gate at both exact endpoint pairs.
    positive=hi<0
    for d,n in ((dl,nh),(dh,nl)):
        need("nearest_gate",bool(100*(d-C*n)**2<=(C*n)**2)==positive)
    return dict(closest_words=[1]*4,optimal_feasibility="POSSIBLE" if positive else "IMPOSSIBLE",
                eta_minus_tenth_floor=lo,eta_minus_tenth_ceil=hi,
                eta_minus_tenth_approx=(hi+lo)/(2*UNITS))


def rowwise_truth(rows,answer):
    # Separate direct interval contractions on actual signed rows. This path
    # neither factors the numerator nor shifts negative exponents away.
    need("rowwise_tail",2*B<4**101*factorial(101))
    weights={}
    for x in set(r[0] for r in rows):
        l=h=B
        for j in range(100,0,-1):
            l=B+abs(x)*l//(512*j)
            h=B-((-abs(x)*h)//(512*j))
        h+=int(x!=0)
        if x<0:
            l,h=B*B//h,-((-B*B)//l)
        weights[x]=l,h
    dl=dh=0
    nl=[0]*4
    nh=[0]*4
    for x,y,*r in rows:
        a,b=weights[x]
        dl+=a
        dh+=b
        for j,t in enumerate(r):
            nl[j]+=min(t*a,t*b)
            nh[j]+=max(t*a,t*b)
    for l,h in zip(nl,nh):
        need("direct_coordinate_range",2*C*l>dh and C*h<dl)
    # Each coordinate's squared gap is separately convex in its numerator
    # and mass. Here all are between 1/2 and 1 minimum unit. The gap
    # 100(D-CN)^2-(CN)^2 increases in D and decreases in N in this band.
    gap_hi=sum(100*(dh-C*n)**2-(C*n)**2 for n in nl)
    gap_lo=sum(100*(dl-C*n)**2-(C*n)**2 for n in nh)
    need("direct_four_word_gate",gap_lo<=gap_hi and (gap_hi<0 if
          answer["optimal_feasibility"]=="POSSIBLE" else gap_lo>0))
    for l,h in zip(nl,nh):
        a=(10*dl-11*C*h)*UNITS//(10*C*h)
        b=-((-(10*dh-11*C*l)*UNITS)//(10*C*l))
        need("rowwise_offset_agreement",a==answer["eta_minus_tenth_floor"] and
             b==answer["eta_minus_tenth_ceil"])


def raw_entry(rows,a,b,W):
    # Direct signed row contraction and a fresh grouped zero test at every
    # joint projected integer, independent of any candidate screening rules.
    groups=defaultdict(lambda:[0,0,0,0])
    mass=x0=x1=x2=x3=0
    for x,y,v0,v1,v2,v3 in rows:
        u,v=a*x,b*y
        weight=W[u]*W[v]
        mass+=weight
        x0+=weight*v0
        x1+=weight*v1
        x2+=weight*v2
        x3+=weight*v3
        g=groups[u+v]
        g[0]+=v0
        g[1]+=v1
        g[2]+=v2
        g[3]+=v3
    mask=sum(1<<j for j in range(4) if all(not g[j]for g in groups.values()))
    nums=tuple(v//(1<<124)for v in (mass,x0,x1,x2,x3))
    d=nums[0].bit_length()-40
    p=max(0,max(abs(t)for t in nums[1:]).bit_length()-39)
    need("shifts",310<=d<=321 and 0<=p<=329)
    need("projection",mask==(15 if a==0 else 0))
    return nums,d,p,mask


def independent_centers(rows,W):
    # Alternate factorization specific to the two transformed wires. The
    # single key at y=1 has zero signed vector; all other keys have y=0.
    counts=Counter(r[0] for r in rows)
    xstar,=tuple(x for x,y,*v in rows if y==1)
    P=1<<234
    mass={}
    column={}
    for a in range(-16,17):
        mass[a]=P*sum(c*W[a*x] for x,c in counts.items())
        column[a]=(sum(4*comb(13,j)*(-1)**(13-j)*W[a*(j-55)] for j in range(14))<<110)
    out={}
    for a,b in ALL:
        d=(mass[a]+W[a*xstar]*(W[b]-P))>>124
        out[a,b]=(d,*([column[a]]*4))
    return out


def overlay_index(j):
    if j<400:
        return 15472+j
    block,k=divmod(j-400,8)
    return block*512+504+k


def location(index):
    return 512*(index//18)+28*(index%18)


def layout(entries):
    # Assemble with explicit bit positions and scatter each suffix byte
    # to its physical location. A second pass decodes with byte slices.
    eligible=[i for i,(_,d,p,mask) in enumerate(entries) if mask!=15 and -2<=p-d+125<=5]
    chosen={j:i for i,j in enumerate(eligible[:64])}
    need("suffix_mode",32<len(eligible) and 0<len(chosen)<=64)
    data=bytearray(15872)
    base=bytearray(15872)
    suffix=bytearray()
    for i,(v,d,p,mask) in enumerate(entries):
        drops=(d,p,p,p,p)
        top=[x>>k for x,k in zip(v,drops)]
        need("top_width",1<<39<=top[0]<1<<40 and all(-(1<<39)<=w<1<<39 for w in top[1:]))
        block=sum((w%(1<<40))<<(40*j) for j,w in enumerate(top))
        block+=p<<200
        block+=(mask+16*(d-310))<<216
        start=location(i)
        base[start:start+28]=block.to_bytes(28,"little")
        if i in chosen:
            pos=chosen[i]
            block+=(33+pos)<<209
            for x,k in zip(v,drops):
                word=(x>>(k-16))&65535
                suffix.extend(word.to_bytes(2,"little"))
        data[start:start+28]=block.to_bytes(28,"little")
    for j,z in enumerate(suffix):
        data[overlay_index(j)]=z
    return bytes(data),bytes(base),bytes(suffix),eligible


def readback(packet,entries,alternate):
    padding=packet[15472:]+b"".join(packet[512*i-8:512*i] for i in range(1,31))
    need("packet_size",len(packet)==15872 and len(padding)==640)
    n=0
    occupied=set()
    targeted={}
    for i,q in enumerate(ALL):
        slot,at=divmod(i,18)
        at=512*slot+28*at
        entry=packet[at:at+28]
        need("entry_disjoint",len(entry)==28 and not occupied.intersection(range(at,at+28)))
        occupied.update(range(at,at+28))
        counts=alternate[q]
        d=counts[0].bit_length()-40
        p=max(0,max(abs(w) for w in counts[1:]).bit_length()-39)
        mask=15 if q[0]==0 else 0
        need("independently_reconstructed",entries[i]==(counts,d,p,mask))
        t=entry[26]//2
        need("metadata",entry[27]==16*(d-310)+mask and entry[25]+256*(entry[26]%2)==p)
        top=tuple(int.from_bytes(entry[5*k:5*k+5],"little",signed=k>0) for k in range(5))
        need("high_fields",top==(counts[0]//(1<<d),*(x//(1<<p) for x in counts[1:])))
        selected=mask!=15 and d-127<=p<=d-120 and n<64
        need("tier_address",t==(33+n if selected else 0))
        if selected:
            tail=padding[10*n:10*n+10]
            low=tuple(int.from_bytes(tail[2*j:2*j+2],"little")for j in range(5))
            need("low_fields",tuple(x*65536+y for x,y in zip(top,low))==
                 (counts[0]//(1<<(d-16)),*(v//(1<<(p-16)) for v in counts[1:])))
            if q==(1,0):
                targeted=dict(query=q,ordinal=i,entry_offset=at,entry_hex=entry.hex(),code=t,
                    suffix_index=n,suffix_hex=tail.hex(),suffix_offsets=[overlay_index(10*n+j)for j in range(10)],
                    unrefined_d=d,unrefined_p=p,mask=mask)
            n+=1
    need("overlay_partition",set(range(15872))-occupied=={overlay_index(j)for j in range(640)})
    need("zero_padding",not any(padding[10*n:]))
    need("target_refined",bool(targeted))
    return targeted


def analyze(name,W,z):
    rows,wire,meta=read_wire(name)
    answer=truth(rows,z)
    rowwise_truth(rows,answer)
    entries=[raw_entry(rows,a,b,W)for a,b in ALL]
    alternate=independent_centers(rows,W)
    packet,base,extra,eligible=layout(entries)
    address=readback(packet,entries,alternate)
    stream=sha256()
    for values,d,p,mask in entries:
        stream.update(b"".join(t.to_bytes(47,"little",signed=True)for t in values))
    meta.update(truth=answer,packet_sha256=digest(packet),base_sha256=digest(base),target=address,
                full_center_stream_sha256=stream.hexdigest(),eligible_count=len(eligible),
                eligible_by_first_coordinate=dict(Counter(ALL[i][0] for i in eligible)),
                selected_count=len(extra)//10,used_suffix_bytes=len(extra),zero_spare_bytes=640-len(extra),
                suffix_sha256=digest(extra),query_count=len(entries),
                all_masked=sum(mask==15 for _,d,p,mask in entries))
    return meta,wire,packet,base,extra,entries


def differing(a,b):
    need("equal_length",len(a)==len(b))
    return sum(x!=y for x,y in zip(a,b))


def run():
    start=time.process_time()
    wall=time.monotonic()
    z=root()
    W=weights(z)
    lower,raw0,packet0,base0,tail0,entries0=analyze("lower",W,z)
    upper,raw1,packet1,base1,tail1,entries1=analyze("upper",W,z)
    need("distinct_inputs",raw0!=raw1)
    need("opposite_truth",lower["truth"]["optimal_feasibility"]=="POSSIBLE" and
         upper["truth"]["optimal_feasibility"]=="IMPOSSIBLE")
    comparison=dict(input_bytes_different=differing(raw0,raw1),base_bytes_different=differing(base0,base1),
        suffix_bytes_different=differing(tail0,tail1),packet_bytes_different=differing(packet0,packet1),
        packet_length=len(packet0),all_packet_bytes_equal=(packet0==packet1),
        mass_centers_different=sum(m[0][0]!=n[0][0]for m,n in zip(entries0,entries1)),
        numerator_vectors_different=sum(m[0][1:]!=n[0][1:]for m,n in zip(entries0,entries1)))
    for k,v in PIN.items():
        need("source_stable",digest((SOURCE/(k+".bin")).read_bytes())==v)
    print(json.dumps(dict(result="CONFIRMED" if packet0==packet1 else "NOT_CONFIRMED",lower=lower,upper=upper,
           comparison=comparison,checks=dict(CHECKS),total_checks=sum(CHECKS.values()),
           root_lower=z[0],root_upper=z[1],root_denominator=B,root_denominator_bits=BITS,eta_offset_units=UNITS,
           axis_floor_sha256=digest(b"".join(W[k].to_bytes(30,"little")for k in AXIS)),
           query_schedule_sha256=digest(bytes(x+16 for q in ALL for x in q)),
           verifier_sha256=digest(Path(__file__).read_bytes()),
           runtime=dict(cpu_affinity=sorted(os.sched_getaffinity(0)),python=sys.version,linux=os.uname().release,
             machine=os.uname().machine,optimize=sys.flags.optimize,isolated=sys.flags.isolated,
             no_site=sys.flags.no_site,cpu_seconds=round(time.process_time()-start,6),
             wall_seconds=round(time.monotonic()-wall,6))),indent=2,sort_keys=True))
    if packet0!=packet1:
        raise SystemExit(2)


if __name__=="__main__":
    run()

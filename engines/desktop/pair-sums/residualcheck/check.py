"""Independent arithmetic and synthetic properties of Desktop's two residual codes."""
import collections, json, sys, math, random
from bisect import bisect_left
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import half as candidate
import receiver
import pair_sum as summaries

S,C,E=2**133,2**85,3206557
SEED=38061439
rng=random.Random(SEED)
BF=[f if e==0 else (128+f) << (e-1) for e in range(255) for f in range(128)]
Z=(0,)*64
stats=collections.Counter()

def check(ok,msg):
    if not ok:raise ValueError(msg)

def refused(fn,*x):
    try:fn(*x)
    except (ValueError,OverflowError):return True
    return False

def nearest(p,q):
    """Binary-search representable magnitudes. Return integers in units of 2^-133."""
    a=abs(p)*S
    h=bisect_left(BF,-(-a//q))
    i=min([h]+([h-1] if h else []),key=lambda k:(abs(BF[k]*q-a),k%2))
    return (-1 if p<0 else 1)*BF[i]

def grid_checks():
    check((S,C,E)==(candidate.S,candidate.C,candidate.E),'constants')
    for j,v in enumerate(BF):
        for sign in (-1,1):
            w=j+(32768 if sign<0 else 0)
            check(candidate.unword(w)==sign*v,'decoder')
            check(candidate.word(sign*v)==(w if v else 0),'encoder')
            if j==0:continue
            for dx in (-1,0,1):
                c=2*(v+BF[j-1])+dx
                target=BF[j-int(dx<0 or (not dx and j%2==1))]
                check(candidate.cast(sign*c,4*S)==sign*target,'rounding at midpoint')
                stats['BF16_midpoint_and_neighbor_sign_cases']+=1
    check(candidate.readhex('0000'*64)==Z,'zero')
    for bad in ('8000','7f80','ff80','7fc0','ffff','AABB'):
        check(refused(candidate.readhex,bad+'0000'*63),'noncanonical word')
    check(refused(candidate.readhex,'0000'*63),'short payload')
    check(refused(candidate.cast,2**128,1),'overflow')
    check(candidate.cast(-1,4*S)==0,'negative underflow')
    # Forward exact fractions, different from the candidate Horner recurrence.
    last=E
    for tick in range(-768,769):
        x=F(tick,256)
        t=y=F(1)
        for j in range(1,31):t*=x/j;y+=t
        p=C*y//1
        check(last<p==candidate.expgrid(tick),'grid progression')
        last=p
    check(1+math.ceil(F(C*3**31*32,29*math.factorial(31)))==E,'tail')
    return {'BF16_finite_words':2*len(BF),'ticks':1537,'negative_zero':'wire rejected, integer zero canonicalized to +0'}

def codebook(cls,b):
    """Specify the two alphabets independently by a nearest rule or contiguous bins."""
    n=2**b;h=32//n
    if cls is candidate.Small:
        levels=[-16+h//2+i*h for i in range(n)]
        return {x:(levels[i],i) for x in range(-16,17)
                for i in [min(range(n),key=lambda a:(abs(levels[a]-x),a%2))]}
    bins={};lo=-16
    for i in range(n):
        hi=lo+h+(i==n//2)
        for v in range(lo,hi):bins[v]=(lo+hi-1,i)
        lo=hi
    return bins

def codes():
    for cls in (candidate.Small,candidate.Half):
        for b in cls.widths:
            lut=codebook(cls,b)
            for k in range(33):
                v=[(j+k)%33-16 for j in range(64)]
                t=[lut[x][0] for x in v]
                enc=sum(lut[x][1]<<(b*j) for j,x in enumerate(v))
                data,levels=cls.encode(v,b)
                check(levels==t and enc==int.from_bytes(data,'little') and len(data)==8*b,'encoding')
                check(cls.expand(data)==sum(a<<(128*j) for j,a in enumerate(t)),'packed lanes')
                stats['quantizer_coordinate_cases']+=64
    check(candidate.delta_byte(Z,Z)==0,'zero delta')
    for j,sgn in product(range(64),[-1,1]):
        v=Z[:j]+(sgn,)+Z[j+1:]
        check(candidate.delta_byte(Z,v)==j+1+64*(sgn<0),'unit delta')
        check(candidate.delta_byte(v,v) is None,'double delta')

def tot(rows,weights):
    return tuple(sum(t*w for t,w in zip(col,weights,strict=True)) for col in zip(*rows))
def norm(v):return sum(x*x for x in v)
def gram(rows,mass,centered):
    n=sum(mass);u=tot(rows,mass)
    return [[(n if centered else 1)*sum(m*v[i]*v[j] for m,v in zip(mass,rows))
             -(u[i]*u[j] if centered else 0) for j in range(64)] for i in range(64)]

def psd_shift(A,L):
    """Exact Schur elimination of L I - A. Rescale every step by the old pivot."""
    B=[[(L if i==j else 0)-x for j,x in enumerate(r)] for i,r in enumerate(A)]
    den=1
    for j,row in enumerate(B):
        p=row[j]
        if not p:
            check(all(x==0 for x in row[j:]),'zero pivot')
            continue
        check(p>0,'unsafe spectral cap')
        for i in range(j+1,64):
            q=B[i][j]
            for k in range(j+1,64):
                v=p*B[i][k]-q*row[k]
                B[i][k],rem=divmod(v,den)
                check(rem==0,'nonintegral pivot')
        den=p
    stats['spectral_caps_checked']+=1

def physical(vs,m,pairs):
    g=candidate.geometry(vs,m,pairs,candidate.spectral_cap)
    check(g.G==gram(vs,m,True),'value Gram')
    if pairs:
        check(sorted(k for pair in pairs for k in pair)==list(range(len(vs))),'not a covering')
        diff=[tuple(a-b for a,b in zip(vs[i],vs[j])) for i,j in pairs]
        gd=gram(diff,[m[i] for i,j in pairs],False)
        check(g.D==[[sum(m)*x for x in r] for r in gd],'difference Gram')
        check(g.T==[[2*x-y for x,y in zip(r,s)] for r,s in zip(g.G,g.D)],'sum Gram')
    for a,l in ((g.G,g.L),(g.T,g.LT),(g.D,g.LD)):
        if a:psd_shift(a,l)
    return SimpleNamespace(target=10,n=sum(m),m=m,U=tot(vs,m),geo=g,sw=bool(pairs and g.LD and 100*g.LT<=g.LD),pairs=pairs)

def make(st,vs,cls,b,hi=None):
    """Rebuild all decoded level vectors, errors and Grams directly from integer rows."""
    side=cls(vs,st,b,b,hi,directional=True)
    d=side.units;m=st.m;packed=side.paired
    h=[None]*len(m)
    errors=collections.defaultdict(list)
    for i,j in st.pairs if packed else enumerate([None]*len(m)):
        table=codebook(cls,hi if hi and m[i]>1 else b)
        h[i]=[table[x][0] for x in vs[i]]
        if packed:
            check(m[i]==m[j] and norm([x+y for x,y in zip(vs[i],vs[j])])<=1,'bad pair')
            h[j]=[d*(x+y)-a for x,y,a in zip(vs[i],vs[j],h[i])]
        errors[m[i] if packed else 0].append([d*x-y for x,y in zip(vs[i],h[i])])
    for (mass,rows),G,L in zip(sorted(errors.items()),side.cov,side.L,strict=True):
        check(G==gram(rows,[1]*len(rows) if packed else m,not packed),'residual Gram')
        psd_shift(G,L)
    check(len(side.cross)==len(side.L)*(len(side.L)-1)//2,'number of couplings')
    for i,j,cap in side.cross:
        # Frobenius norm from all cross-row inner products, without either Gram.
        a,c=[errors[k] for k in sorted(errors)][i],[errors[k] for k in sorted(errors)][j]
        bound=sum(sum(x*y for x,y in zip(v,w))**2 for v in a for w in c)
        check(cap==min(bound,side.L[i]*side.L[j]),'cross bound')
        stats['cross_caps_checked']+=1
    st.side=side
    return h

def query(vs,st,ticks,r):
    p=[candidate.expgrid(t) for t in ticks]
    m=st.m
    q=[a-b for a,b in zip(p,r,strict=True)]
    w=[a*b for a,b in zip(m,q)]
    v=tot(vs,w)
    check(sum(w)>0,'proxy denominator')
    return candidate.Query((),sum(w),v,tuple(nearest(x,16*sum(w)) for x in v),
                           sum(a*b for a,b in zip(p,m)),r,p)

def truth(vs,m,P,z,target=10):
    # Denominator-cleared true inequality for the full box p_i +/- E.
    # Use exact equal-score cancellation or a flat score before the interval test.
    groups={}
    for p,v,w in zip(P,vs,m,strict=True):
        row=groups.setdefault(p,[0]*64)
        for i,x in enumerate(v):row[i]+=w*x
    if all(not any(a) for a in groups.values()):return 'MISS' if any(z) else 'PASS'
    if len(groups)==1:
        u=next(iter(groups.values()))
        return 'PASS' if target**2*norm(S*x-16*sum(m)*y for x,y in zip(u,z))<=S*S*norm(u) else 'MISS'
    N=tot(vs,[a*b for a,b in zip(P,m)]);D=sum(a*b for a,b in zip(P,m))
    eps=tot([list(map(abs,v)) for v in vs],m)
    l=r=u=v=0
    for x,t,w in zip(N,z,eps):
        a=abs(S*x-16*D*t)
        h=E*(S*w+16*abs(t)*sum(m))
        l+=max(0,a-h)**2;r+=(a+h)**2
        u+=max(0,abs(x)-w*E)**2;v+=(abs(x)+w*E)**2
    if target**2*r<=S*S*u:return 'PASS'
    if target**2*l>S*S*v:return 'MISS'
    return 'HOLD'

def one(vs,st,h,x,times):
    d=st.side.units;m=st.m;n=st.n
    c=[a*b for a,b in zip(x.P,m)];D=sum(c)
    Vp=tot(vs,c)
    a=sum(r*k for r,k in zip(x.R,m))
    coeff=[w*(n*r-a) for w,r in zip(m,x.R)]
    raw=[d*(n*v+a*u)+y for v,u,y in zip(x.Vq,st.U,tot(h,coeff))]
    g,energies=candidate.regional(st,x,x.R,x.Vq,None)
    check(raw==g.hat and g.units==d,'contraction')
    err=[n*d*v-y for v,y in zip(Vp,g.hat)]
    check(norm(err)<=g.rem**2,'norm bound')
    if st.side.paired:
        ref=[sum((n*mass*(x.R[i]-x.R[j]))**2 for i,j in st.pairs if m[i]==mass) for mass in sorted(set(m))]
        check(energies==ref,'pair energies')
        loose=sum(math.isqrt(v*l)+(math.isqrt(v*l)**2<v*l) for v,l in zip(ref,st.side.L))
        check(g.rem<=loose,'coupling regression')
        stats['coupling_strictly_better']+=int(g.rem<loose and len(ref)>1)
    else:
        check(energies==[n*sum(w*r*r for w,r in zip(m,x.R))-a*a],'ordinary energy')
    _,_,f=candidate.base_stats(st,x)
    check(norm(n*v-y for v,y in zip(Vp,f.hat))<=f.rem**2,'base residual norm')
    zvals={x.Z,Z}
    for tilt in (100,99):
        z=tuple(nearest(tilt*v,1600*n*D*d) for v in raw)
        check(candidate.replace(st,x,g,tilt)==z,'replacement rounding')
        zvals.add(z)
    for s in times:zvals.add(tuple(nearest(s*v,16000*D) for v in Vp))
    for z in sorted(zvals):
        expected=truth(vs,m,x.P,z)
        check(expected!='HOLD','inconclusive independent arithmetic')
        coarse=candidate.ball(st,x,f,z)
        check(coarse in ('HOLD',expected),'base implication')
        first=candidate.ball(st,x,g,z)
        check(first in ('HOLD',expected),'compressed implication')
        val,level=candidate.secondary(st,x,g,z,energies,2)
        check(val in ('HOLD',expected) and (first=='HOLD' or first==val),'directional implication')
        stats['scalar_'+first]+=1
        stats['directional_'+val]+=1
        stats['extra_directional_decisions_'+str(level)]+=int(first=='HOLD' and val!='HOLD')
        stats['independent_'+expected]+=1
    result=candidate.route(st,x,force=True)
    if result['hex'] is not None:
        check(truth(vs,m,x.P,candidate.readhex(result['hex']))=='PASS','routed failure')
        stats['charged_deliveries']+=1
    else:stats['charged_refusals']+=1
    stats['contractions']+=1

def samples():
    # Ordinary rows with and without an available pairing. Include rank deficiency.
    def vec():return tuple(rng.randint(-16,16) for _ in range(64))
    def neg(v):return tuple(-x for x in v)
    yield 'dense',[vec() for _ in range(7)],[1,2,3,17,19,256,511],[]
    yield 'ordinary_with_partition',[vec() for _ in range(8)],[1]*8,[(0,6),(2,5),(4,7),(1,3)]
    t=vec()
    yield 'rank_one',[t,t,neg(t),t],[5,5,3,3],[]
    # A sum of two forces ordinary coding even when the spectral switch is set.
    for name,masses in (('pair_single',[1]*5),('pair_multi',[2,1,10,256,1]),('bad_delta',[1,1,1])):
        pairs=[];vs=[None]*(2*len(masses));m=[0]*len(vs)
        ids=list(range(len(vs)));rng.shuffle(ids)
        for i,weight in enumerate(masses):
            j,k=ids[2*i:2*i+2];pairs.append((j,k))
            m[j]=m[k]=weight
            v=vec();t=list(neg(v))
            if name=='bad_delta' and not i:
                t[0]+=2 if t[0]<=14 else -2
            elif i%3:
                idx=(0 if i%2 else 63)
                change=1 if i%2 else -1
                t[idx]+=change if abs(t[idx]+change)<=16 else -change
            vs[j]=v;vs[k]=tuple(t)
        yield name,vs,m,pairs

def stress():
    for label,vs,m,pairs in samples():
        st=physical(vs,m,pairs)
        configs=[(candidate.Small,2,None),(candidate.Half,4,None)]
        if label=='pair_multi':configs.extend([(candidate.Small,3,4),(candidate.Half,3,4)])
        for cls,b,hi in configs:
            h=make(st,vs,cls,b,hi)
            check(st.side.paired==label.startswith('pair_'),'routing '+label)
            for i in range(30):
                ticks=([0]*len(vs) if not i else [rng.randrange(-768,769) for _ in m])
                r=[rng.randint(-96,96)*candidate.expgrid(t)//(100*2**(i%10)) for t in ticks]
                if i%10==9:r=[0]*len(vs)
                x=query(vs,st,ticks,r)
                one(vs,st,h,x,(880,899,900,901,990,1000,1099,1100,1101,1120))
        sum_guard(vs,st)
    return ['dense','ordinary_with_partition','rank_one','pair_single','pair_multi','bad_delta']

def specials():
    # Scalar original exactly at the 10 percent boundary, above it and below it.
    out={}
    for cls in (candidate.Small,candidate.Half):
        record={}
        for name,rows,ticks,testing in (
                ('boundary',[10,10],[0,0],[8,9,10,11,12]),
                ('center',[0,1],[0,0],[]),
                ('zero',[0,0],[0,0],[0,1]),
                ('opposites',[16,-16,8,-8],[100,100,-200,-200],[0,1])):
            v=[(k,)+Z[1:] for k in rows];m=[1]*len(v)
            st=physical(v,m,[(i,i+1) for i in range(0,len(m),2)])
            make(st,v,cls,3)
            x=query(v,st,ticks,[0]*len(v))
            g,e=candidate.regional(st,x,x.R,x.Vq,None)
            checks=[]
            for t in testing:
                z=(t*(S//16),)+Z[1:]
                ref=truth(v,m,x.P,z)
                s,_=candidate.secondary(st,x,g,z,e,2)
                check(s in ('HOLD',ref),'zero/boundary implication')
                if name=='boundary':check((ref=='PASS')==(t in (9,10,11)),'exact boundary')
                if name=='zero' and t==0:check(s=='PASS','zero/zero')
                checks.append([t,ref,s])
            if name=='center':
                # Choose a nonzero mean with exact 0.99*mean on the BF16 grid.
                u=[(5,)+Z[1:]]*3+[(10,)+Z[1:]]
                w=physical(u,[1]*4,[])
                make(w,u,cls,3)
                xx=query(u,w,[0]*4,[0]*4)
                gg,ee=candidate.regional(w,xx,xx.R,xx.Vq,None)
                zz=(99*S//256,)+Z[1:]
                check(candidate.ingredients(w,xx,gg,zz)[1]==0,'B zero')
                check(candidate.secondary(w,xx,gg,zz,ee,2)[0]=='PASS','B zero pass')
                checks.append(['99/256','PASS','PASS'])
            record[name]=checks
        out[cls.__name__]=record
    return out

def withdrawn_guard():
    seen=[]
    for cls in (candidate.Small,candidate.Half):
        for b in cls.widths:
            if b==1:i,j,c=1,15,0
            elif b==5:i,j,c=0,1,1
            else:i,j,c=1,2,0
            vs=[(w,c)+Z[2:] for w in (i,j)]
            st=physical(vs,[1,1],[(0,1)])
            make(st,vs,cls,b)
            check(st.sw and not st.side.paired,'ordinary fallback')
            ticks=[-512,512]
            x=query(vs,st,ticks,[candidate.expgrid(t)-C for t in ticks])
            g,e=candidate.regional(st,x,x.R,x.Vq,None)
            dropped=candidate.Bundle(g.hat,0,g.units)
            check(truth(vs,st.m,x.P,x.Z)=='MISS','bad control target')
            check(candidate.ball(st,x,dropped,x.Z)=='PASS','omitted charge control')
            check(candidate.secondary(st,x,g,x.Z,e,2)[0]!='PASS','unsafe decision')
            if cls is candidate.Small:
                code=candidate.Coded(vs,st,b)
                check(candidate.coded_guard(st,x,code.stats(st,x),x.Z)!='PASS','legacy regression')
            seen.append((cls.__name__,b))
    return seen

def contracts():
    v=[(k,)+Z[1:] for k in (12,-12,7,-7)]
    m=[1,1,2,2]
    for forbidden in [[(0,1),(1,2)],[(0,2),(1,3)],[(0,1)]]:
        check(refused(candidate.geometry,v,m,forbidden),'invalid pair partition')
    supported=[((0,)*3,(0,)*61,vv,k) for vv,k in zip(v,m)]
    st=candidate.Bank(supported,{(1,6):[2**32]+[0]*6,(1,4):[0]*5},'canonical','base',
                      side=lambda a,s:candidate.Half(a,s,3,4,directional=True))
    check(len(st.keys)==4 and len(set(st.keys))==1,'physical key retention')
    ask=[(('test',0,4,0,1,0),(1,0,0),(0,)*61)]
    x,=st.queries(ask)
    check(x.Z==Z and x.P==[C]*4 and x.R==[0]*4,'bank with duplicate keys')
    candidate.standard_columns(st)
    for ids,co in (([1,1],[2,3]),([6489],[1]),([1],[1<<62]),([1],[True]),([2],[])):
        check(refused(st.residual,x,ids,co),'invalid fit data')
    r,Vf=st.residual(x,[0],[5])
    g,energy=candidate.regional(st,x,r,Vf,None)
    check(not any(g.hat) and not g.rem,'constant fitted residual')
    # A valid word changed in the final coordinate, plus overflow protection.
    check(truth(v,m,x.P,Z[:-1]+(1,))=='MISS','one-word mutation')
    check(refused(st.side.adjust,st,[2**127,0,0,0],0,0,[0]*64),'lane overflow')

def sum_guard(vs,st):
    """An exact check of the lighter one-byte-per-pair route and its ordinary path."""
    local=random.Random(SEED+len(vs))
    st.side=summaries.SumIndex(vs,st)
    s=st.side
    check(s.nbytes==(len(st.pairs) if s.paired else 0),'delta charge')
    for tickid in range(14):
        m=st.m;n=st.n
        ticks=[local.randint(-768,768) for _ in m]
        P=[candidate.expgrid(t) for t in ticks]
        R=[p*local.randint(-9,9)//(10*(tickid+1)) for p in P]
        x=query(vs,st,ticks,R)
        g,e=s.estimate(st,R,x.Vq)
        coeff=[a*w for a,w in zip(P,m)]
        Vp=tot(vs,coeff)
        if s.paired:
            physical=[sum(n*m[i]*(R[i]-R[j])*(vs[i][k]-vs[j][k]) for i,j in st.pairs) for k in range(64)]
            check(g.units==2 and g.hat==[2*n*v-r for v,r in zip(Vp,physical)],'sum units')
            check(e==[n*sum(m[i]*(R[i]-R[j])**2 for i,j in st.pairs)],'delta energy')
        else:
            check(g.units==1,'ordinary units')
        check(norm(g.units*n*v-a for v,a in zip(Vp,g.hat))<=g.rem**2,'delta norm')
        for scale in (880,900,990,1000,1100,1120):
            z=tuple(nearest(scale*v,16000*sum(coeff)) for v in Vp)
            expected=truth(vs,m,P,z)
            check(expected!='HOLD','sum comparison inconclusive')
            status,level=candidate.secondary(st,x,g,z,e,2)
            check(status in ('HOLD',expected),'sum implication')
            stats['sum_'+('paired_' if s.paired else 'ordinary_')+status]+=1
        for target in (10,11,16,25,50,100,200):
            for f in (g,candidate.Bundle([n*v for v in Vp],0,1)):
                z=tuple(nearest(h,16*n*sum(coeff)*f.units) for h in f.hat)
                for test in (z,tuple(-t for t in z)):
                    valid=summaries.quality(st,x,f,test,target)
                    verdict=truth(vs,m,P,test,target)
                    check(verdict!='HOLD','quality reference undecided')
                    check(not valid or verdict=='PASS','unsafe quality')
                    stats['quality_'+str(target)+'_tried']+=1
                    stats['quality_'+str(target)+'_proved']+=int(valid)
        state=summaries.start(st,x)
        if state['hex'] is not None:
            check(truth(vs,m,P,candidate.readhex(state['hex']))=='PASS','sum delivery')
        check(state['original'] in ('HOLD',truth(vs,m,P,x.Z)),'sum original')

def exact_checks():
    """Compare constant-score and cancellation shortcuts against direct physical rows."""
    output={}
    def check_methods(st,vs,x,name,expected):
        def no_fit(_):raise ValueError('unexpected proof request')
        for arm,cls in (('quick',candidate.Small),('keep',candidate.Half),('sum',summaries.SumIndex)):
            st.arm=arm
            st.side=(cls(vs,st,3,4,directional=True) if arm=='keep' else cls(vs,st))
            intent=receiver.exact_group(st,x)
            if expected is None or expected=='no_exact':
                check(intent==expected,'invalid shortcut')
                if arm=='sum':
                    state=summaries.start(st,x)
                    check(state['original']!='PASS','sum zero misclassification')
                    check(state['delta_sweeps']==1+(expected=='no_exact'),'failed probe charge')
                continue
            check(intent[2]==expected,'exact shortcut missing')
            before=truth(vs,st.m,x.P,x.Z)
            if arm=='sum':
                state=summaries.start(st,x)
                prior,words=state['original'],state['hex']
                check(state['kind']==expected,'sum exact route')
                check(state['delta_sweeps']==(expected=='paired_zero'),'exact probe charge')
            else:
                detail={}
                prior,role,words=receiver.score(st,x,no_fit,detail)
                check(detail['kind']==expected and detail['code_bytes']==intent[-1],'shortcut charge')
            check(prior==before and truth(vs,st.m,x.P,candidate.readhex(words))=='PASS','exact delivery')
            check((candidate.readhex(words)==x.Z)==(prior=='PASS'),'exact retention')
            output[name]=[expected,prior]
            stats['exact_receiver_checks']+=1
    vs=[(7,)+Z[1:],(11,)+Z[1:]]
    st=physical(vs,[1,3],[])
    x=query(vs,st,[-768,-768],[0,0])
    for t in (8,9,10,11,12):
        x.Z=(t*S//16,)+Z[1:]
        check_methods(st,vs,x,'constant_'+str(t),'constant_score')
    # Only the per-score sums vanish. Four nonzero signed deltas are required.
    vs=[];m=[]
    for j,w in enumerate((1,2,1,2)):
        a=10+j
        vs.extend([(a,)+Z[1:],(-a,)+Z[1:63]+(1 if j<2 else -1,)])
        m.extend([w,w])
    st=physical(vs,m,[(0,1),(2,3),(4,5),(6,7)])
    check(st.sw and not any(st.U),'pair zero fixture')
    for test,ticks,kind in [
            ('exact',[332,332,-145,-145]*2,'paired_zero'),
            ('cross_score',[332,332,-145,-145,331,331,-145,-145],'no_exact'),
            ('one_tick',[332,332,-145,-145,331,332,-145,-145],None)]:
        x=query(vs,st,ticks,[candidate.expgrid(t)-C for t in ticks])
        check(x.Z==Z,'constant proxy')
        check_methods(st,vs,x,test,kind)
        if test=='exact':
            x.Z=Z[:-1]+(1,)
            check_methods(st,vs,x,'mutated_low_bit',kind)
        else:
            check(truth(vs,m,x.P,Z)=='MISS','bad cancellation expected')
            output[test]=['ordinary proof required','MISS']
    return output

def same_state():
    """The same physical rows, including a repeated key, arrive in reverse order."""
    rows=[]
    for i,w in enumerate((1,3,4,2)):
        for sg in (1,-1):
            a=(0,0,0) if i!=2 else (sg,4,0)
            v=tuple(sg*(2*((k+i)%15)-14) for k in range(64))
            rows.append((a,(0,)*61,v,w))
    poly={(1,6):[2**32]+[0]*6,(1,4):[0]*5}
    for arm in ('quick','keep','sum'):
        def seal(rs):
            if arm=='sum':
                st=summaries.create(rs,poly)
                meta=summaries.bind(st)
            else:
                st=receiver.table(rs,poly,arm)
                meta=receiver.identity(st)
            check(st.side.paired,'expected exact pairs')
            ask=[(('test',0,8,0,1,0),(1,0,0),(0,)*61)]
            x,=st.queries(ask)
            check(len(st.keys)==8 and len(set(st.keys))==3,'duplicate keys')
            return meta['seal'],receiver.query_identity(meta['seal'],x,ask[0][1],ask[0][2])
        a=seal(rows)
        check(a==seal(rows[::-1]),'order drift')
        other=list(rows)
        v=list(rows[0][2]);v[63]+=1
        other[0]=(rows[0][0],rows[0][1],tuple(v),rows[0][3])
        b=seal(other)
        check(a[0]!=b[0] and a[1]!=b[1],'input mutation invisible')
        stats['order_and_mutation_bindings']+=1


def run():
    result={'seed':SEED,'grid':grid_checks()}
    codes()
    result['stress_streams']=stress()
    result['specials']=specials()
    result['withdrawn_guard_false_PASS_if_ordinary_uncertainty_dropped']=withdrawn_guard()
    contracts()
    result['exact_routes']=exact_checks()
    same_state()
    for status in ('PASS','MISS','HOLD'):
        check(stats['scalar_'+status] and stats['directional_'+status],'exercise all decisions')
    check(sum(stats['extra_directional_decisions_'+str(i)] for i in (1,2))>0,'directional benefit not exercised')
    check(stats['coupling_strictly_better']>0,'cross cap gain missing')
    result['counts']=stats
    result['status']='PASS'
    print(json.dumps(result,sort_keys=True,indent=2))

if __name__=='__main__':run()


"""Independent integer checks for the proposed pair correction.

Rows have the form (positive mass, integer V tuple, P, f, phi). P is an
integer weight, f is a proxy, phi is an additional known scalar feature.
The receiver sees the pair symbols and aggregate moments, not raw V.
"""
from math import gcd
from itertools import product
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import random,json

S=1<<133
SEED=71931849


def require(test,why):
    if not test:raise ValueError(why)


def digest(x):return sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def dot(x,y):return sum(a*b for a,b in zip(x,y,strict=True))
def norm(x):return dot(x,x)
def lin(a,x,b,y):return tuple(a*s+b*t for s,t in zip(x,y,strict=True))
def times(a,x):return tuple(a*t for t in x)
def weighted(v,w):return tuple(dot(w,col) for col in zip(*v,strict=True))
def gram(v):
    cols=tuple(zip(*v,strict=True))
    return tuple(tuple(dot(x,y) for y in cols) for x in cols)
def quad(G,t):return dot(t,weighted(G,t))
def q4(v):
    # nearest multiple of four to 2v, ties to an even multiple
    a,b=divmod(v,2)
    return 4*(a+(a&1)*b)


def seal(rows,pairs,mode='delta',explicit=None):
    require(rows and len(rows)%2==0 and len(pairs)*2==len(rows) and
            all(len(pair)==2 and all(type(j)==int for j in pair) for pair in pairs) and
            sorted(j for pair in pairs for j in pair)==list(range(len(rows))),'partition')
    v=[r[1] for r in rows]
    dim=len(v[0])
    require(dim>0 and all(type(w)==int and w>0 and len(z)==dim and
            all(type(t)==int and abs(t)<=16 for t in z) and
            type(p)==int and p>0 and type(f)==type(h)==int for w,z,p,f,h in rows),'input domain')
    require(mode in ('delta','q4','explicit'),'code mode')
    if mode=='explicit':
        require(explicit is not None and len(explicit)==len(pairs) and
             all(len(x)==dim and all(type(t)==int for t in x) for x in explicit),'code shape')
    data=[];E=[]
    for k,(i,j) in enumerate(pairs):
        delta=lin(1,v[i],1,v[j])
        require(norm(delta)<=1,'sum symbol')
        x=delta if mode=='delta' else tuple(q4(t) for t in v[i]) if mode=='q4' else explicit[k]
        E.append(lin(2,v[i],-1,x))
        data.append((i,j,delta,x))
    m=tuple(r[0] for r in rows)
    phi=tuple(r[4] for r in rows)
    state=dict(n=sum(m),mass=m,phi=phi,pairs=tuple(data),U=weighted(v,m),gram0=gram(E),
               Vphi=weighted(v,[w*h for w,h in zip(m,phi)]))
    query=dict(P=tuple(r[2] for r in rows),f=tuple(r[3] for r in rows),
               Vf=weighted(v,[w*r[3] for w,r in zip(m,rows)]))
    return state,query,E


def centered(G,scale,v):
    return tuple(tuple(scale*z-a*b for z,b in zip(row,v,strict=True)) for row,a in zip(G,v,strict=True))


def receive(s,q):
    n=s['n'];m=s['mass'];X=s['pairs'];phi=s['phi']
    delta=[k[2] for k in X]
    codes=[k[3] for k in X]
    residual=lin(1,q['P'],-1,q['f'])
    def diff(v):
        return tuple(m[i]*v[i]-m[j]*v[j] for i,j,_,_ in X)
    def shift(v):return weighted(delta,[m[j]*v[j] for i,j,_,_ in X])
    def moment(v,V):
        return lin(2,lin(1,V,-1,shift(v)),-1,weighted(codes,diff(v)))
    ones=(1,)*len(m)
    d=diff(ones);c=diff(residual);b=diff(phi)
    D=norm(d) or 1
    a=dot(c,d)
    M=moment(ones,s['U'])
    H0=lin(2*n*D,lin(1,q['Vf'],1,shift(residual)),n*D,weighted(codes,c))
    H=lin(1,H0,n*a,M)
    G=centered(s['gram0'],D,M)
    A=n*n*(D*norm(c)-a*a)
    require(A>=0,'projection energy')
    first=dict(H=H,G=G,A2=A,D=D)
    h=dot(d,b)
    k=D*norm(b)-h*h
    require(k>=0,'rank')
    u=lin(D,b,-h,d)
    mu=lin(D,moment(phi,s['Vphi']),-h,M)
    t=dot(c,u)
    second=None
    if k:
        second=dict(H=lin(k,H,n*t,mu),G=centered(G,k,mu),A2=k*A-n*n*t*t,D=k*D)
        require(second['A2']>=0,'projection energy 2')
    return first,second,dict(d=d,c=c,a=a,M=M,k=k,u=u,mu=mu,t=t,H0=H0)


def raw(rows):
    return weighted([r[1] for r in rows],[r[0]*r[2] for r in rows]),sum(r[0]*r[2] for r in rows)


def verify(rows,pairs,mode,dirs,explicit=None):
    s,q,E=seal(rows,pairs,mode,explicit)
    one,two,l=receive(s,q)
    n=s['n'];D=one['D'];M=l['M'];d=l['d'];c=l['c'];a=l['a'];k=l['k']
    require(M==weighted(E,d) and l['mu']==weighted(E,l['u']),'moment identity')
    require(dot(d,l['u'])==0 and norm(l['u'])==D*k,'orthogonal second direction')
    true,den=raw(rows)
    J=times(n,weighted(E,lin(D,c,-a,d)))
    require(lin(1,one['H'],1,J)==times(2*D*n,true),'first identity')
    J2=lin(k,J,-n*l['t'],l['mu']) if k else None
    if k:
        require(lin(1,two['H'],1,J2)==times(2*k*D*n,true),'second identity')
        require(0<=two['A2']<=k*one['A2'],'energy contraction')
    for v in dirs:
        projected=tuple(dot(row,v) for row in E)
        g=D*norm(projected)-dot(projected,d)**2
        require(g==quad(one['G'],v) and g>=0,'Gram identity')
        require(dot(J,v)**2<=one['A2']*g,'directional bound')
        # The unprojected variant is legitimate if it uses both unprojected factors.
        J0=times(n*D,weighted(E,c))
        require(lin(1,l['H0'],1,J0)==times(2*D*n,true) and
                dot(J0,v)**2<=(n*D)**2*norm(c)*norm(projected),'valid uncentered factorization')
        if k:
            g2=k*g-dot(projected,l['u'])**2
            require(0<=g2<=k*g and g2==quad(two['G'],v),'Gram contraction')
            require(dot(J2,v)**2<=two['A2']*g2,'second direction')
            require(two['A2']*g2<=k*k*one['A2']*g,'normalized directional contraction')
    # Primitive d scales all projected quantities together.
    z=gcd(*d) or 1
    require(D%(z*z)==0 and a%z==0 and all(x%z==0 for x in M) and
           all(x%(z*z)==0 for x in one['H']+J) and one['A2']%(z*z)==0,'primitive normalization')
    return one,two,J,l


def truth(rows,Z,p):
    rawnum,den=raw(rows)
    return p*p*norm(lin(S,rawnum,-16*den,Z))<=S*S*norm(rawnum)


def decide(rows,certificate,Z,p):
    # Test-only guard for the exact P objective. No approximation to exp is assumed.
    n=sum(r[0] for r in rows);W=sum(r[0]*r[2] for r in rows)
    scale=16*2*n*certificate['D']*W
    K=(p*p-1)*S
    B=lin(K,certificate['H'],-p*p*scale,Z)
    G=certificate['G'];A=certificate['A2']
    r2=(p*scale)**2*norm(Z);h2=A*quad(G,B);ell2=A*sum(row[i] for i,row in enumerate(G))
    require(h2>=0 and ell2>=0,'direction domain')
    left=r2-norm(B)-K*K*ell2
    if left>=0 and left*left>=4*K*K*h2:return 'PASS'
    gap=norm(B)-r2
    if gap>0 and gap*gap>4*K*K*h2:return 'MISS'
    return 'HOLD'


def check_vote(rows,cert,Z,p):
    vote=decide(rows,cert,Z,p)
    if vote!='HOLD':require((vote=='PASS')==truth(rows,Z,p),'guard versus direct inequality')
    return vote


def nearest_bf16(x,den):
    m=abs(x)*S
    step=1<<max(0,(m//den).bit_length()-8)
    a,b=divmod(m,step*den)
    val=step*(a+int(2*b>step*den or (2*b==step*den and a%2)))
    require(val<=255<<253,'finite BF16')
    return -val if x<0 else val


def center_trial(rows,cert):
    scale=32*cert['D']*sum(r[0] for r in rows)*sum(r[0]*r[2] for r in rows)
    return tuple(nearest_bf16(x,scale) for x in cert['H'])


def exhaustive():
    counts=Counter();transitions=Counter()
    for masses in product((1,2,3),repeat=4):
        for residual in product((-1,0,1),repeat=4):
            for v in ((3,-3,-1,1),(1,0,-2,1)):
                rows=[(m,(x,),2+r,2,h) for m,x,r,h in zip(masses,v,residual,(1,-1,-1,1))]
                for mode in ('delta','q4'):
                    one,two,J,_=verify(rows,[(0,1),(2,3)],mode,[(1,)])
                    counts['cases']+=1
                    counts['first_exact']+=int(J==(0,))
                    counts['independent_second_direction']+=int(two is not None)
                    counts['one_unequal_pair']+=int((masses[0]!=masses[1])+(masses[2]!=masses[3])==1)
                    # Keep the exact same proposed words across both guards.
                    for p in (10,200):
                        z=center_trial(rows,one)
                        old=check_vote(rows,one,z,p)
                        new=check_vote(rows,two,z,p) if two else old
                        transitions[f'{p} {old} to {new}']+=1
    return dict(counts=counts,constant_candidate_transitions=transitions)


def ceilroot(x):
    from math import isqrt
    t=isqrt(x)
    return t+(t*t<x)


def envelope(rows,certificate,Z,p,E):
    from math import isqrt
    n=sum(r[0] for r in rows);W=sum(r[0]*r[2] for r in rows)
    require(E>=0 and W>n*E,'positive denominator')
    u=2*certificate['D']
    K=(p*p-1)*S
    B=lin(K,certificate['H'],-16*p*p*u*n*W,Z)
    G=certificate['G'];A=certificate['A2']
    h=ceilroot(A*quad(G,B));ell2=A*sum(row[i] for i,row in enumerate(G))
    U=weighted([r[1] for r in rows],[r[0] for r in rows])
    drift=lin(K,U,-16*p*p*n,Z)
    # ||V_i|| <=128 in 64 dimensions. Centered Gram trace <= (128n)^2.
    M=u*n*E*(ceilroot(norm(drift))+K*128*n)
    lower=isqrt((16*p*u*n*(W-n*E))**2*norm(Z))
    upper=ceilroot((16*p*u*n*(W+n*E))**2*norm(Z))
    if ceilroot(norm(B)+2*K*h+K*K*ell2)+M<=lower:return 'PASS'
    if norm(B)-2*K*h>(upper+M)**2:return 'MISS'
    return 'HOLD'


def change(rows,eta):
    return [(m,v,P+e,f,h) for (m,v,P,f,h),e in zip(rows,eta,strict=True)]


def boundary():
    q=1<<85
    E=3206557
    result=[]
    for p,v,a,b,zs in ((10,15,1,1,(144,176)),(200,10,13,6,(199,201))):
        for z in zs:
            Z=(z*(S//512),)
            for diff in (-1,0,1):
                rows=[(2,(v,),a*q+diff,q,1),(1,(-v,),b*q,q,2)]
                one,_,J,_=verify(rows,[(0,1)],'delta',[(1,)])
                vote=check_vote(rows,one,Z,p)
                require(J==(0,) and vote!='HOLD','exact singleton')
                if diff==0:require(vote=='PASS','equality')
                safe=envelope(rows,one,Z,p,E)
                for eta in product((-E,0,E),repeat=2):
                    if safe!='HOLD':require((safe=='PASS')==truth(change(rows,eta),Z,p),'envelope boundary')
                result.append(dict(p=p,z_over_512=z,weight_adjustment=diff,exact_P=vote,unknown_error=safe))
    require(sum(r['exact_P']=='MISS' for r in result)==4,'adjacent sign')
    zeros=[]
    for t in (-1,0,1):
        rows=[(2,(15,),q,q,1),(1,(-15,),2*q+t,q,1)]
        one,_,_,_=verify(rows,[(0,1)],'delta',[(1,)])
        zeros.append(check_vote(rows,one,(0,),10))
    require(zeros==['MISS','PASS','MISS'],'zero condition')
    return dict(nonzero=result,zero_candidate=zeros,base=q,E=E)


def vectors():
    rng=random.Random(SEED)
    profiles=[
        [(1,1)]*4,
        [(2,1)]+[(1,1)]*15,
        [(64,64),(8,8)]+[(1,1)]*14,
        [(4,2),(8,4),(4,6),(2,2)],
        [(128,1),(1,128),(13,7),(6,1),(4,4)],
        [(1,256),(255,1),(67,3),(8,8)]+[(1,1)]*8,
        [(1,2),(2,1),(4,7),(11,33)]*8,
        [(2,1)]+[(1,1)]*255]
    stats=Counter();error_votes=Counter();seals=[]
    for masses in profiles:
        rows=[]
        for i,(a,b) in enumerate(masses):
            vi=tuple(rng.randint(-16,16) for _ in range(64))
            vj=[-x for x in vi]
            if i%3:
                j=rng.randrange(64)
                vj[j]+=1 if vj[j]<16 else -1
            for m,v in ((a,vi),(b,tuple(vj))):
                p=(1<<85)+rng.randint(-(1<<82),1<<82)
                f=p+rng.randint(-(1<<79),1<<79)
                rows.append((m,v,p,f,rng.randint(-8,8)))
        pairs=[(i,i+1) for i in range(0,len(rows),2)]
        dirs=[tuple(rng.randint(-32,32) for j in range(64)) for _ in range(3)]
        dirs.append((1,)+(0,)*63)
        order=list(range(len(rows)));rng.shuffle(order)
        inv={x:i for i,x in enumerate(order)}
        rp=[(inv[i],inv[j]) for i,j in pairs];rng.shuffle(rp)
        for mode in ('delta','q4'):
            one,two,J,l=verify(rows,pairs,mode,dirs)
            stats['profiles']+=1
            stats['physical_rows']+=len(rows)
            stats['second_enabled']+=int(two is not None)
            stats['direction_checks']+=len(dirs)
            # Fresh row order, physical pair remap and independently shuffled pair list.
            a,b,j,_=verify([rows[i] for i in order],rp,mode,dirs)
            require((a,b,j)==(one,two,J),'row-order change')
            # Flip selected pairs. Use transformed codes, not unrelated rounding.
            s,q,_=seal(rows,pairs,mode)
            flip=[];xnew=[]
            for k,(i,j,delta,x) in enumerate(s['pairs']):
                rev=k%3!=1
                flip.append((j,i) if rev else (i,j))
                xnew.append(lin(2,delta,-1,x) if rev else x)
            a,b,j,_=verify(rows,flip,'explicit',dirs,xnew)
            require((a,b,j)==(one,two,J),'orientation covariance')
            seals.append(digest([s,q]))
            stats['order_checks']+=1;stats['orientation_checks']+=1
            E=3206557
            for cert in (one,two):
                if cert is None:continue
                for p in (10,200):
                    for Z in (center_trial(rows,cert),(0,)*64):
                        check_vote(rows,cert,Z,p)
                        vote=envelope(rows,cert,Z,p,E)
                        error_votes[vote]+=1
                        for _ in range(3):
                            eta=[rng.choice((-E,0,E)) for r in rows]
                            if vote!='HOLD':
                                require((vote=='PASS')==truth(change(rows,eta),Z,p),'adverse perturbation')
                                stats['definitive_perturbation_checks']+=1
    return dict(counts=stats,envelope_votes=error_votes,fixture_sha256=digest(seals))


def false_pass(case,rows,real,bad,num,den):
    Z=(num*S//den,)
    require(num*S%den==0 and nearest_bf16(num,den)==Z[0],'BF16 candidate')
    require(decide(rows,bad,Z,10)=='PASS' and not truth(rows,Z,10),'bad variant did not fail')
    good=check_vote(rows,real,Z,10)
    N,Q=raw(rows)
    y=Fraction(N[0],16*Q);z=Fraction(num,den)
    return dict(name=case,rows=rows,correct=real,bad=bad,actual_y=str(y),candidate=str(z),
                relative_error=str(abs((z-y)/y)),bad_vote='PASS',correct_vote=good)


def examples():
    ex=[]
    onepair=[(2,(3,),2,1,1),(1,(-3,),2,1,0)]
    real,_,_,s=verify(onepair,[(0,1)],'delta',[(1,)])
    ex.append(false_pass('omit_parallel_mean',onepair,real,dict(real,H=s['H0']),1,32))
    twopair=[(2,(3,),1,1,1),(1,(-3,),1,1,0),(1,(3,),2,1,1),(1,(-3,),1,1,0)]
    real,_,_,s=verify(twopair,[(0,1),(2,3)],'delta',[(1,)])
    ex.append(false_pass('subtract_ordinary_pair_mean',twopair,real,dict(real,G=((0,),)),1,32))
    tied=[(1,(0,),1,1,1),(1,(1,),3,1,0)]
    before,_,_,_=verify(tied,[(0,1)],'q4',[(1,)])
    real,_,_,s=verify(tied,[(1,0)],'q4',[(1,)])
    ex.append(false_pass('reverse_requantize_reuse_stale_Gram',tied,real,dict(real,G=before['G']),1,64))
    multi=[(2,(3,),11,10,1),(1,(-3,),3,2,0),(2,(-3,),2,2,1),(1,(3,),3,2,0)]
    real,_,J,s=verify(multi,[(0,1),(2,3)],'delta',[(1,)])
    require(s['a']==0 and real['D']==2 and real['A2']%2==0,'scale example')
    ex.append(false_pass('lose_factor_D_in_energy',multi,real,dict(real,A2=real['A2']//2),3,32))
    # One allowed perturbation can switch an exact endpoint. This is a box
    # witness only; it does not assert that any specific Taylor remainder attains it.
    w=1<<85
    base=[(2,(15,),w,w,1),(1,(-15,),w,w,0)]
    real,_,_,_=verify(base,[(0,1)],'delta',[(1,)])
    rel=(9*S//32,)
    require(check_vote(base,real,rel,10)=='PASS' and not truth(change(base,(1,0)),rel,10)
            and envelope(base,real,rel,10,3206557)=='HOLD','missing weight budget')
    return dict(false_passes=ex,omitting_weight_budget={'base':w,'eta':[1,0],
        'exact_P_vote':'PASS','actual_perturbed_vote':'MISS','charged_vote':'HOLD'})


def wider():
    rows=[]
    for i in range(256):
        m=512 if i==0 else 2 if i==1 else 1
        rows.extend([(m,(16,),3,2,1),(1,(-16,),2,1,0)])
    ps=[(2*i,2*i+1) for i in range(256)]
    one,_,_,l=verify(rows,ps,'delta',[(1,)])
    s,_,_=seal(rows,ps)
    x=one['G'][0][0]
    require(s['n']==1024 and gcd(*l['d'])==1 and x>=1<<32,'width pressure')
    return dict(pairs=len(ps),n=s['n'],d_prefix=l['d'][:4],D=one['D'],M=l['M'][0],
                gram_unprojected=s['gram0'][0][0],gram_projected=x,signed_bits=x.bit_length()+1)


def spectral():
    # Remove common n and K, and inspect the bound itself at B=0.
    # Each e is attainable with delta=e, V_i=e and V_j=0.
    E=((1,0),(1,0),(0,1),(0,1))
    c=(1,1,1,0)
    G=gram(E);G2=gram(E[1:])
    a=norm(c);apr=norm(c[1:]);offset=E[0]
    require(G==((2,0),(0,2)) and G2==((1,0),(0,2)),'diagonal')
    old=a*2
    base=norm(offset)+apr*2
    h2=apr*quad(G2,offset)
    require(base<old and 4*h2>(old-base)**2,'separate spectral upper')
    return dict(old_sq=old,new_sq='5 + 2 sqrt(2)',G=G,Gprime=G2,c=c,shift=offset,
        implication='The composite spectral upper bound may loosen after a shift. Keep earlier successes.')


def binding():
    rows=[(2,(1,),7,4,1),(1,(-1,),3,2,0),(1,(1,),2,1,1),(1,(0,),1,3,-1)]
    pairs=[(0,1),(2,3)]
    s,q,E=seal(rows,pairs,'q4')
    first,second,_=receive(s,q)
    expected=(digest(s),digest(q),10)
    def accept(st,ask,p,cert):
        return (digest(st),digest(ask),p)==expected and cert==receive(st,ask)[0]
    require(accept(s,q,10,first),'positive control')
    s2,q2,_=seal(rows,[(1,0),(2,3)],'q4')
    changed=list(s['pairs']);i,j,delta,x=changed[1];changed[1]=(i,j,(0,),x)
    bad={
        'different orientation and proof':(s2,q2,10,receive(s2,q2)[0]),
        'missing proof':(s,q,10,None),
        'different mass':(dict(s,mass=(1,2,1,1)),q,10,first),
        'different delta':(dict(s,pairs=tuple(changed)),q,10,first),
        'wrong moment':(dict(s,U=(0,)),q,10,first),
        'wrong Gram':(dict(s,gram0=((0,),)),q,10,first),
        'different fit':(s,dict(q,f=(1,1,1,1)),10,first),
        'different weight':(s,dict(q,P=(7,3,2,2)),10,first),
        'wrong target':(s,q,200,first),
        'missing energy':(s,q,10,{k:v for k,v in first.items() if k!='A2'}),
        'changed numerator':(s,q,10,dict(first,H=(0,))),
    }
    for label,args in bad.items():require(not accept(*args),label)
    malformed=[
        ('nonpair',[(2,(2,),7,4,1)]+rows[1:2]+[(1,(3,),2,1,1),rows[3]],pairs),
        ('overlap',rows,[(0,1),(1,2)]),('odd',rows[:-1],pairs),('missing',rows,pairs[:1]),
        ('zero mass',[(0,*rows[0][1:])]+rows[1:],pairs),
        ('negative mass',[(-1,*rows[0][1:])]+rows[1:],pairs),
        ('boolean mass',[(True,*rows[0][1:])]+rows[1:],pairs),
        ('weight zero',[(2,(1,),0,4,1)]+rows[1:],pairs)]
    for label,r,p in malformed:
        try:seal(r,p)
        except ValueError:pass
        else:raise AssertionError('accepted '+label)
    return dict(positive=1,rejected_bindings=list(bad),rejected_inputs=[x[0] for x in malformed])


def run():
    return dict(scope='Synthetic CPU exact integer checks, no producer imports or study records',
        seed=SEED,exhaustive=exhaustive(),boundary=boundary(),vectors=vectors(),negative=examples(),
        width=wider(),spectral=spectral(),binding=binding())


if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))

"""Run with python3 -IBS check_guards.py. No archived programs or dependencies."""
from fractions import Fraction as F
import json
from math import factorial, isqrt
from pathlib import Path
from random import Random
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from joint_guard import split_twice, split_decision, upper_sq, strict_miss, up


def check(ok,msg):
    if not ok:
        raise ArithmeticError(msg)


def sq(v):
    return sum(x*x for x in v)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))


def columns(A):
    return list(zip(*A,strict=True))


def mul(G,b):
    return [dot(row,b) for row in G]


def gram(A,scale):
    cols=columns(A)
    return [[scale*dot(u,v) for u in cols] for v in cols]


def quad(G,b):
    return dot(b,mul(G,b))


def cap(G):
    H=G
    for _ in range(3):
        H=[[dot(a,b) for b in H] for a in H]
    return min(sum(r[j] for j,r in enumerate(G)),up(up(up(max(sum(map(abs,r)) for r in H)))))


def data(V,r,B,e,K,E):
    # n times the centered columns without rational division.
    n=len(V)
    U=list(map(sum,columns(V)))
    X=[[n*v-u for v,u in zip(row,U)] for row in V]
    def scaled_gram(A):
        Y=gram(A,1)
        check(all(z%n==0 for row in Y for z in row),'Gram divisibility')
        return [[z//n for z in row] for row in Y]
    G=scaled_gram(X)
    Yp=[[x+y for x,y in zip(a,b)] for a,b in zip(X[::2],X[1::2],strict=True)]
    Ym=[[x-y for x,y in zip(a,b)] for a,b in zip(X[::2],X[1::2],strict=True)]
    Gp,Gm=scaled_gram(Yp),scaled_gram(Ym)
    check(all(x+y==2*z for a,b,c in zip(Gp,Gm,G) for x,y,z in zip(a,b,c)),'complement')
    L,Lp,Lm=map(cap,(G,Gp,Gm))
    F0=n*sq(r)-sum(r)**2
    q=n*sum((x-y)**2 for x,y in zip(r[::2],r[1::2],strict=True))
    p=2*F0-q
    J=[dot(col,[x+y for x,y in zip(r,e)]) for col in columns(X)]
    Z=[b+K*j for b,j in zip(B,J)]
    m1,m2=quad(G,B),sq(mul(G,B))
    mp,mm=quad(Gp,B),quad(Gm,B)
    check(mp+mm==2*m1 and max(map(abs,e))<=E,'quadratic forms or error')
    nE=n*E
    c=K*(up(F0)+nE)
    b2=sq(B)
    a=(b2,c,L,m1,m2)
    pctl=(p,q,Lp,Lm,L,mp,mm,nE)
    th,tl=split_twice(*pctl)
    H=sq(Z)
    check(2*abs(dot(B,J))<=th and 4*sq(J)<=tl**2,'support estimates')
    check(4*H<=4*b2+4*K*th+(K*tl)**2,'split bound')
    new=upper_sq(*a)
    old=b2+2*c*up(m1)+c*c*L
    check(H<=new<=old,'resolvent bound')
    check(not strict_miss(*a,up(H)),'false strict rejection')
    # Baseline in the illustrated theorem, with outward rounding.
    tm,dm=up(p)+up(2*nE*nE),up(q)+up(2*nE*nE)
    h=tm*up(mp)+dm*up(mm)
    l=tm*up(Lp)+dm*up(Lm)
    check(th<=h and tl<=l,'paired outward comparison')
    return dict(a=a,pctl=pctl,th=th,tl=tl,h=h,l=l,K=K,target=H,old=old,new=new)


C=1<<85
S=1<<133
K=99*S
frac=F(32*C*3**31,29*factorial(31))
E=1+(frac.numerator+frac.denominator-1)//frac.denominator
check(E==3206557,'Taylor remainder')


def verdict(info,margin,hi):
    b2,c,L,m1,m2=info['a']
    th,tl,K=info['th'],info['tl'],info['K']
    old_split=split_decision(b2,K,info['h'],info['l'],margin,hi)
    old_unsplit=('PASS' if margin>=0 and min(info['old'],(up(b2)+c*up(L))**2)<=margin**2 else
                 'MISS' if b2-c*up(m1)>up(b2)*hi else 'HOLD')
    sharp_split=split_decision(b2,K,th,tl,margin,hi)
    sharp_global=('PASS' if margin>=0 and info['new']<=margin**2 else
                  'MISS' if strict_miss(*info['a'],hi) else 'HOLD')
    return dict(old_unsplit=old_unsplit,old_split=old_split,sharp_split=sharp_split,
                sharp_unsplit=sharp_global)


def actual(V,r,zz,E=E):
    # s_i=0, P_i=C, e_i=0. Pad all examples with zero columns to dimension 64.
    # The three active coordinates below suffice since zero padding is exact.
    n=len(V)
    check(n==len(r) and all(len(row)==len(zz)<=64 for row in V),'shape')
    check(all(type(k) is int and abs(k)<=256 for k in zz),'BF16')
    Z=[k*(S//1024) for k in zz]
    U=list(map(sum,columns(V)))
    D=n*C
    f=[C-x for x in r]
    B=[K*(n*dot(col,f)+sum(r)*u)-1600*n*D*z for col,u,z in zip(columns(V),U,Z)]
    L=[K*u-1600*n*z for u,z in zip(U,Z)]
    M=n*E*up(sq(L))
    margin=isqrt((160*n*(D-n*E))**2*sq(Z))-M
    hi=up((160*n*(D+n*E))**2*sq(Z))+M
    y=[F(x,16*n) for x in U]
    z=[F(k,1024) for k in zz]
    err=sq([x-y0 for x,y0 in zip(z,y)])
    truth='PASS' if 100*err<=sq(y) else 'MISS'
    d=data(V,r,B,[0]*n,K,E)
    check(d['target']==sq([n*C*(K*u-1600*n*v) for u,v in zip(U,Z)]),'W identity')
    flags=verdict(d,margin,hi)
    check(set(flags.values())<={truth,'HOLD'},'wrong decision')
    return dict(truth=truth,relative_error_squared=str(err/sq(y)) if sq(y) else 'target_zero',
                **flags),d,(margin,hi)


def sign(i,j):
    return (-1)**((i&j).bit_count())


def examples():
    records={}
    # Equal plus/minus Grams. Witnesses have zero residual correlation with V.
    V=[(6*(sign(i,2)+sign(i,1)),4+sign(i,4)+sign(i,3)) for i in range(8)]
    for name,h,z,truth in [('resolvent',20,(1,237),'PASS'),('dual',41,(17,223),'MISS')]:
        r=[h*(sign(i,6)+sign(i,5))*(C//1024) for i in range(8)]
        out,_,_=actual(V,r,z)
        check(out['old_unsplit']==out['old_split']=='HOLD' and
              out['sharp_unsplit']==out['truth']==truth,name)
        records[name]=out
    V=[(6*sign(i,2),10*sign(i,1),4) for i in range(8)]
    r=[19*(2*sign(i,6)+sign(i,5))*(C//1024) for i in range(8)]
    out,_,_=actual(V,r,(0,0,253))
    check(out['old_unsplit']==out['old_split']=='HOLD' and
          out['sharp_split']==out['truth']=='PASS','split')
    records['split']=out
    # If the residual indexing and paired Gram disagree, a false acceptance
    # becomes possible despite every residual-energy scalar being nonnegative.
    V=[(12,),(-4,),(12,),(-4,)]
    r=[C//4,-C//4,C//4,-C//4]
    out,d,(margin,hi)=actual(V,r,(128,))
    p,q,*rest=d['pctl']
    wrong=split_decision(d['a'][0],K,*split_twice(p+q,0,*rest),margin,hi)
    check(out['truth']=='MISS' and wrong=='PASS','mispaired control')
    records['deliberately_misaligned']={**out,'invalid_certificate_if_maps_mixed':wrong}
    # Exact boundary controls exploit the known zero remainder at s=0.
    for zz in (144,176):
        out,_,_=actual([(2,),(3,),(2,),(3,)],[0,0,0,0],(zz,),0)
        check(out['relative_error_squared']=='1/100' and
              out['sharp_unsplit']==out['sharp_split']==out['truth']=='PASS','boundary')
        records['closed_edge_'+str(zz)]=out
    for zz in (0,1):
        out,_,_=actual([(0,),(0,)],[0,0],(zz,))
        check(out['sharp_unsplit']==out['sharp_split']==out['truth']==('PASS' if not zz else 'MISS'),'zero')
        records['zero_'+str(zz)]=out
    return records


def random_controls(seed=158077,count=1000):
    rng=Random(seed)
    tighter=more_separations=0
    for _ in range(count):
        n=2*rng.randint(1,5)
        width=rng.randint(1,5)
        K=rng.randint(1,10)
        E=rng.randint(0,2)
        V=[[rng.randint(-8,8) for j in range(width)] for i in range(n)]
        r=[rng.randint(-20,20) for i in range(n)]
        B=[rng.randint(-10000,10000) for j in range(width)]
        e=[rng.randint(-E,E) for i in range(n)]
        d=data(V,r,B,e,K,E)
        tighter+=int(d['new']<d['old'])
        b2,c,L,m1,m2=d['a']
        # Choose an endpoint just above the old support-function threshold.
        hi=max(0,(b2-c*up(m1))//max(1,up(b2))+1)
        if strict_miss(*d['a'],hi):
            check(hi**2<d['target'],'miss inside radius')
            more_separations+=1
        flags=verdict(d,hi,hi)
        check(('PASS' not in flags.values() or d['target']<=hi**2) and
              ('MISS' not in flags.values() or d['target']>hi**2),'false classification')
    return dict(seed=seed,count=count,resolvent_strictly_smaller=tighter,
                strict_at_selected_synthetic_threshold=more_separations)


if __name__=='__main__':
    check(split_decision(0,1,0,0,-1,1)=='HOLD','negative margin')
    check(split_twice(0,0,0,0,0,0,0,2)==(0,0),'zero caps')
    for bad in (lambda:split_twice(0,-1,0,0,0,0,0,0),
                lambda:upper_sq(1,1,1,1,0),
                lambda:strict_miss(1,1,0,1,0,1),
                lambda:split_decision(1,1,0,0,10,5)):
        try:bad()
        except ValueError:pass
        else:raise AssertionError('invalid domain')
    out=dict(remainder=E,examples=examples(),random_controls=random_controls(),
             status='PASS',scope='Synthetic algebra and zero-score attention only')
    print(json.dumps(out,indent=2,sort_keys=True))

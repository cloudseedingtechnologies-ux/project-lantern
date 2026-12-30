"""Second challenge. No kernel, outcome or decision imports."""
from decimal import Context,Decimal
from fractions import Fraction
from math import comb
from random import Random
def panel(seed):
    r=Random(int(seed,16))
    ctx=Context(prec=96)
    for i in range(32):
        for family in ('adjacent','strided','duplex','epsilon'):
            sign=r.choice((-1,1));axis=r.randrange(4);sgn=r.choice((-1,1))
            rows=[]
            def add(k,m,dim=0):
                while m:
                    t=max(-128,min(128,m));m-=t
                    v=[0]*4;v[(axis+dim)%4]=sgn*t
                    rows.append((sign*k,*v))
            def perturb(k,d,a,dim=0):
                for j in range(d+1):
                    add(k+j,(-1)**j*comb(d,j)*a,dim)
            if family=='epsilon':
                d=15+i%2;k=r.randint(-128,128-d)
                perturb(k,d,r.choice((1,2)))
                qs=(1,-1,4,16)
                pad=0
            else:
                q=r.randint(7,16)if family!='adjacent'else r.randint(13,16)
                qs=(q,q-1,-q,16 if q!=16 else 11)
                h=r.randint(-128,-104);u=r.randint(102,128)
                gap=1 if family=='adjacent' else r.randint(2,13)
                # Rational approximation to exp(q*gap/512). It only shapes the challenge.
                ratio=Fraction(ctx.exp(ctx.divide(Decimal(q*gap),Decimal(512))))
                limit=r.randint(730,4700)if family=='adjacent'else r.randint(17000,38500)
                t=ratio.limit_denominator(limit)
                a,b=t.numerator,t.denominator
                # Fit within 2048 rows. For duplex two axes share a target ratio.
                repeat=max(1,80000//(a+b))
                a*=repeat;b*=repeat
                add(h,a);add(h+gap,-b)
                deg=r.randint(6,9);perturb(u-deg,deg,r.randint(1,3))
                if family=='duplex':
                    move=r.randint(4,23)
                    add(h+move,-a,1);add(h+move+gap,b,1)
                    perturb(u-deg-r.randint(0,4),deg,1,1)
                pad=r.randint(h,u)
            if len(rows)>2048:raise ArithmeticError('panel width')
            rows.extend([(sign*pad,0,0,0,0)]*(2048-len(rows)))
            r.shuffle(rows)
            yield family,i,6+i%2,rows,[q*sign for q in qs]

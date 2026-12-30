"""Post-score width study. The policy sees only bins, query and exponential triplet.
This module caps the recovery work. The coefficient finder is separate from the proof.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from signed import *
from finish import primitive
from math import isqrt
B=8+(264<<45)
# 0.1 - 3e-13 = 9.99999999997 percent
need(11*(22*B+11)*10**13 < 3*100*(1<<96),'uniform')
def guard(d,n,c,z):
    w=tuple(c**k<<(184*(6-k)) for k in range(7))
    def contract(v):return sum(a*b for a,b in zip(w,v))
    D=contract(d)
    a=b=0
    for v,q in zip(n,z):
        h=(contract(v)<<96)//D
        a+=h*h
        b+=(h-(decode(q)<<96))**2
    return 10*(isqrt(b)+int(isqrt(b)**2!=b))+11*B<=isqrt(a)
class Over(Exception):pass
class Budget:
    def __init__(self):
        self.bits=0;self.steps=0;self.products=0
    def product(self,x,y):
        self.products+=1
        if x.bit_length()+y.bit_length()>2558 or self.products>8192:raise Over()
        a=x*y;self.bits=max(self.bits,a.bit_length())
        return a
    def diff(self,x,y):
        a=x-y;self.bits=max(self.bits,a.bit_length())
        if self.bits>2559:raise Over()
        return a
    def step(self):
        self.steps+=1
        if self.steps>192:raise Over()
    def common(self,a,b):
        a,b=primitive(a),primitive(b)
        while b:
            while len(a)>=len(b):
                self.step()
                g=gcd(a[-1],b[-1]);u=b[-1]//g;v=a[-1]//g
                c=[self.product(x,u) for x in a]
                k=len(a)-len(b)
                for j,x in enumerate(b):
                    c[j+k]=self.diff(c[j+k],self.product(x,v))
                a=primitive(c)
            a,b=b,a
        return a
    def div(self,f,g):
        v=list(f);q=[0]*(len(f)-len(g)+1)
        for i in range(len(q)-1,-1,-1):
            self.step()
            q[i],r=divmod(v[i+len(g)-1],g[-1])
            need(not r,'divide')
            for j,y in enumerate(g):v[i+j]=self.diff(v[i+j],self.product(q[i],y))
        need(not any(v),'rem')
        return trim(q)
    def mul(self,a,b):
        r=[0]*(len(a)+len(b)-1)
        for i,x in enumerate(a):
            for j,y in enumerate(b):r[i+j]=self.diff(r[i+j],-self.product(x,y))
        return trim(r)
    def factor(self,F):
        f=primitive(F);u=self.common(f,[i*f[i] for i in range(1,len(f))])
        w=self.div(f,u);i=1;s=q=(1,)
        while len(w)>1:
            v=self.common(w,u);a=self.div(w,v)
            if i%2:q=self.mul(q,a)
            for _ in range(i//2):s=self.mul(s,a)
            w=v;u=self.div(u,v);i+=1
            need(i<=13,'degree')
        need(f==self.mul(self.mul(s,s),q),'witness')
        if sum(map(abs,q))>=1<<601:raise Over()
        return tuple(sg(F[-1])*x for x in q)
def check(d,n,T,trip):
    z,f,s,m,_=surface(d,n,T,trip)
    safe=guard(d,n,trip[1],z)
    b=Budget();over=False
    if s is None:
        try:s=sign_test(b.factor(f),T,trip,184)[0]
        except Over:over=True
    return z,safe,s,b,over

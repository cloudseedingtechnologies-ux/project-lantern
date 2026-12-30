from runpy import run_path
from pathlib import Path
from math import isqrt
globals().update({k:v for k,v in run_path(str(Path(__file__).with_name('relative.py'))).items() if not k.startswith('__')})
def pad(W,p):
   rem=W-len(p)
   assert rem>=0
   return (0,)*(rem//2)+p+(0,)*((rem+1)//2)
def counts(W,B,spare):
   assert spare%2==W%2 or not spare%2 and not W%2
   return tuple(B+(abs(2*i-W+1)<spare) for i in range(W))
def junction(W,a,b):
   p=pad(W,prod(a))
   q=pad(W,prod(b))
   c=counts(W,2,2048-2*W)
   D=measure(c)
   B=((1090*D-isqrt(10597*D*D)//2)//99)>>126
   # sqrt(100+99*25.75) = sqrt(10597)/2. 99*10+10 = 1000
   B=((1000*D-isqrt(10597*D*D)//2)//99)>>126
   for target,v in ((D>>127,max(a,b)),(B,a)):
       cap=tuple(128*m-max(abs(x),abs(y) if target==(D>>127) else 0) for x,y,m in zip(p,q,c))
       exp=int(820-log2(value(runs(*v))))+17
       print('junction',W,v,exp)
       f,fp,rem=fit(cap,target,exp)
       print('error ratio', abs(rem)/value(runs(*b if target==(D>>127) else a)))
def ballast(W,h):
   a=pad(W,prod(h))
   common=2048-sum(map(abs,a))//2
   c=counts(W,1,common-W)
   cap=tuple(128*m for m in c)
   D=measure(c)+measure(tuple(map(abs,a)))//2
   print('stable rows',sum(c),common,'threshold',820-log2(value(runs(*h)))+126)
   for u in (105,225):
       f,p,rem=fit(cap,(D*u//99)>>126,round(820-log2(value(runs(*h)))+134))
if __name__=='__main__':
    junction(810,(31,23,8,1),(31,19,13,1))
    junction(762,(29,18,11,1),(29,19,12,1))
    ballast(706,(23,12,2))

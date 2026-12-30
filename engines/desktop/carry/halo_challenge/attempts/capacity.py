from runpy import run_path
from pathlib import Path
globals().update({k:v for k,v in run_path(str(Path(__file__).with_name('faster.py'))).items() if not k.startswith('__')})
def pad(W,p):
   rem=W-len(p)
   assert rem>=0 and not rem%2
   return (0,)*(rem//2)+p+(0,)*(rem//2)
def counts(W,B,spare,layers):
   return tuple(B+layers*(abs(2*i-W+1)<spare//layers) for i in range(W))
def basecase(d,lo,hi):
    W=810
    p=pad(W,prod((31,23,8,1)))
    c=counts(W,2,2048-2*W,1)
    D=measure(c)
    with localcontext(Context(prec=220)):
       b=Decimal(10)+(10-(100+99*Decimal('25.75')).sqrt())/99
       B=int(b*D)>>126
    for target,k in ((D>>127,1),(B,3)):
       cap=tuple(128*m-k*abs(x) for x,m in zip(p,c))
       print('newcap',min(cap))
       f,fp,rem=fit(cap,target,373)
       print('fits',all(abs(x)<=m for x,m in zip(fp,cap)))
def ballast(W,h):
   a=pad(W,prod(h))
   common=2048-sum(map(abs,a))//2
   c=counts(W,1,common-W,1)
   cap=tuple(128*m for m in c)
   D=measure(c)+measure(tuple(map(abs,a)))//2
   print('stable rows',sum(c),common,'threshold',820-log2(value(runs(*h)))+126)
   f,p,rem=fit(cap,(D*10//11)>>126,380)
if __name__=='__main__':
    basecase(0,0,0)
    ballast(785,(23,14,2))

from runpy import run_path
from pathlib import Path
globals().update({k:v for k,v in run_path(str(Path(__file__).with_name('relative_trials.py'))).items() if not k.startswith('__')})
def sweep(W,h,centers):
   a=pad(W,prod(h))
   common=2048-sum(map(abs,a))//2
   for core in centers:
       mid=common-W-core
       assert W>=mid>=core and W%2==mid%2==core%2
       c=tuple(1+(abs(2*i-W+1)<mid)+(abs(2*i-W+1)<core) for i in range(W))
       cap=tuple(128*m for m in c)
       D=measure(c)+measure(tuple(map(abs,a)))//2
       print('center',W,mid,core,'threshold',820-log2(value(runs(*h)))+126)
       for u in (105,225):
           f,p,rem=fit(cap,(D*u//99)>>126,round(820-log2(value(runs(*h)))+133))
           if abs(rem)*(1<<130)>value(runs(*h)):break
       else:
           print('SUCCESS')
           return True
if __name__=='__main__':
    sweep(704,(23,12,2),[212,256,288,160,128,240])

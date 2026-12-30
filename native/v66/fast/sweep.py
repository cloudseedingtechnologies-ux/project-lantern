"""Python cold fixtures, Q45 exact comparator, alternating order and raw CPU timings."""
from native_test import *
from itertools import permutations
import random
def main():
 rng=random.Random(32017)
 cases=[]
 fns=[test,c.CDLL('./lut.so').gate66,c.CDLL('./fused.so').gate66]
 for f in fns:f.argtypes=test.argtypes
 checked=0
 for l,k,v,q in samples():
  arr=args(k,v,q)
  kh,vh,x,y,rep=arr
  for m in (1,2):
   b=seal(k[4:516],v[4:516],m)
   for t in (1,2,3,4,5,7,10,11,15,20,50,99):
    a=(b,len(b),m,kh.ctypes.data,vh.ctypes.data,len(kh),x.ctypes.data,len(q),t,y.ctypes.data,rep.ctypes.data)
    check(test(*a)==0);target=y.copy();code=rep.copy()
    for f in fns[1:]:
     y.fill(0);rep.fill(0)
     check(f(*a)==0 and np.array_equal(y,target) and np.array_equal(rep,code))
    checked+=1
    if t==10:cases.append((l,m,len(q),arr,a,target,code))
 print("parity group-format-target rows",checked)
 with open('fastwall.csv','w') as log:
  wr=csv.writer(log);wr.writerow('label mode heads iteration version us'.split())
  for rep in range(12):
   rng.shuffle(cases)
   for l,m,h,owner,a,target,code in cases:
    for j in list(permutations(range(3)))[rep%6]:
     f=fns[j];t0=time.perf_counter_ns()
     for _ in range(4):check(f(*a)==0)
     us=(time.perf_counter_ns()-t0)/4000
     check(np.array_equal(owner[-2],target) and np.array_equal(owner[-1],code))
     wr.writerow([l,m,h,rep,['original','table','fused'][j],us])
 rows=list(csv.DictReader(open('fastwall.csv')))
 for g in ('1','3'):
  for m in ('1','2'):
   v=[]
   for b in ('original','table','fused'):
    x=[float(r['us']) for r in rows if r['heads']==g and r['mode']==m and r['version']==b]
    check(len(x)==108);v.append(np.median(x))
   print(g,m,np.round(v,2).tolist(),round(float(v[0]/v[2]),3))
if __name__=='__main__':main()

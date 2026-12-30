"""Deterministic interpolation and precision refinement. Development only."""
import sys,math,bisect,json
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
from three import *
M=1<<126
D2=val([8]*256,2)
N=256
def values(c):return [round(float(val(a,j)*M/val([8]*len(c),j)),5)for a,j in [(c,1),(c,2),(c,3),(c[::-1],1)]]
def terms():
 tab=[]
 for j in range(20,44):
  p=poly(F[:j]);d=val(p,2)
  span=N-len(p)
  vals=[w*d for w in W[2][:span+1]]
  for i,v in enumerate(vals):
   for s in [1,2]:
    tab.append((v*s,j,i,-1,s))
    for k in range(i):
     tab.append(((v-vals[k])*s,j,i,k,s))
 return sorted(tab)
@lru_cache(None)
def base(j):return poly(F[:j])
def patch(c,p,limit):
 v,j,i,k,m=p
 a=c[:]
 for s,t in ((i,m),(k,-m)):
  if s<0:continue
  for h,y in enumerate(base(j),s):a[h]+=t*y
 if max(map(abs,a))<=limit:return a
def signed(c):return 11*val(c,2)*M-10*D2
def lg(c):return round(math.log2(abs(signed(c))/D2),4)
def search(c,tab,limit=920):
 start=c
 delta=D2*10/(11*M)-val(c,2)
 moves=[]
 attempts=[]
 for _ in range(30):
  k=bisect.bisect_left(tab,(abs(delta),));s=1 if delta>0 else -1
  opts=[(abs(v-abs(delta)),(v,j,i,b,m*s))for v,j,i,b,m in tab[max(0,k-75):k+75] if abs(v-abs(delta))<abs(delta)]
  best=None
  for err,p in sorted(opts):
   a=patch(c,p,limit)
   if a is not None:
    if err*M/D2<D(2)**-121:attempts.append(a)
    if best is None:best=(a,p)
    if len(attempts)>30:break
  if best is None:break
  c,p=best
  moves.append(p[1:])
  delta-=s*p[0]
  if abs(delta)*M/D2<D(2)**-138:break
 if not attempts:return None
 ans=[]
 for z in [1,-1]:
  ok=[a for a in attempts if signed(a)*z>0 and max(map(abs,a))<=limit]
  if not ok:return None
  ans.append(min(ok,key=lambda a:abs(signed(a))))
 return ans
def main():
 table=terms()
 checks=[]
 for anchor in range(-50,-160,-3):
  mid=61+abs(anchor)%27
  amp=(D(10)/11,(1,-3,4,5,10)[abs(anchor)%5])
  for b,d,t in fit((2,3),[8]*256,anchor,mid,amp=amp,order=8):
   if max(map(abs,b))>755 or max(d)>-7:continue
   a=values(b)
   if not all(.4<abs(z)<13 for z in a):continue
   pair=search(b,table)
   if pair:
    print(anchor,mid,len(t),list(map(lg,pair)),values(pair[0]),max(max(map(abs,q))for q in pair),flush=True)
    checks.append((anchor,mid,t,pair));break
  if len(checks)>=16:break
 print('total',len(checks),flush=True)
 with (H/'deep.json').open('x')as f:json.dump(checks,f)
if __name__=='__main__':main()

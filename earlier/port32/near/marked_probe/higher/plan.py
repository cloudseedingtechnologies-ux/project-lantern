"""Distinct fixed profile F330 stress search."""
import sys
sys.path[:0]=['.','transfer']
from pilot import *
z,_=gen(isqrt(x//99)>>126,34,40,36)
new=x-99*(accum(z)<<126)**2
aim=isqrt(new//99)>>126
def admissible(c):return all(abs(t)<=n*128 for t,n in zip(c,d))
def field(c):return new-99*(accum(c)<<126)**2
def stats(c):
 y=accum(c); gap=field(c)
 print('log2 slack',log2(abs(gap))-2*log2(mass),'sign',gap>0,'valid',admissible(c))
 print('peak',max(map(abs,c)),'extra bits to reach',round(log2(abs(gap))-2*log2(mass)+326))
 threshold=abs(y-aim)
 for i in range(35,45):
  p,vs=ps[i]
  allsingle=[(s,k) for s in (-1,1)for k in range(len(vs))if admissible([j+s*w for j,w in zip(c,grow(p,k))])]
  print(i,'delta vs term',round(threshold/vs[0],6),'valid',len(allsingle),'example',allsingle[:5])
if __name__=='__main__':
 u,_=gen(aim,38,40,0)
 w,_=gen(aim,38,40,17)
 stats(u);stats(w);stats([0]*256)
 for i in range(38,45):
  print(i,len(ps[i][0])-1,len(ps[i][1]))
 print('aim',log2(aim)+126-log2(mass),'target_resid',-326-7-(log2(aim)+126-log2(mass)))

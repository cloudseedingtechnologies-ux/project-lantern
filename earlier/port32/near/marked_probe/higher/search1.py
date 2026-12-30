"""Secondary-lane tiny perturbations by signed finite differences."""
import sys,itertools,time
sys.path.insert(0,'higher')
from plan import *
def proposal():
 c,_=gen(aim,38,40,0)
 delta=aim-accum(c)
 work=[]
 for j in range(41,45):
  p,VV=ps[j]
  for a in range(len(VV)):
   for b in range(len(VV)):
    if a==b:continue
    step=[x-y for x,y in zip(grow(p,a),grow(p,b))]
    yres=delta-(VV[a]-VV[b])
    cost=max(max(0,abs(x+y)-n*128)for x,y,n in zip(c,step,d))
    work.append((abs(yres),cost,j,a,b))
 print('target tolerance',2**(-188.467+165.71))
 for lim in (0,64,128,256,384,512):
  valid=sorted(rec for rec in work if rec[1]<=lim)
  if valid:print(lim,len(valid),[(r/ps[41][1][0],cost,j,a,b)for r,cost,j,a,b in valid[:3]])
 print('residual',delta/ps[41][1][0])
if __name__=='__main__':proposal()

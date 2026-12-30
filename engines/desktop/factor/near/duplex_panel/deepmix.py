"""Secondary development for varied query spacings."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from deepen import *
def main():
 table=terms();keep=[]
 for far in (3,4,5):
  count=0
  for a in range(76):
   anchor=-42-a*2
   mid=56+(5*a+far)%40
   amp=(D(10)/11,(1,-3,4,5,-7,10)[a%6])
   for b,d,t in fit((2,far),[8]*256,anchor,mid,amp=amp,order=10):
    if max(map(abs,b))>850 or max(d)>-2:continue
    def profile(v):
     return [round(float(val(p,j)*M/val([8]*256,j)),5)for p,j in [(v,1),(v,2),(v,far),(v[::-1],1)]]
    v=profile(b)
    if not all(.4<abs(z)<13 for z in v):continue
    pair=search(b,table)
    if pair and all(all(.4<abs(z)<13 for z in profile(p))for p in pair):
     print(far,anchor,mid,len(t),list(map(lg,pair)),profile(pair[0]),max(max(map(abs,q))for q in pair),flush=True)
     keep.append((far,anchor,mid,t,pair));count+=1;break
   if count>=10:break
  print('far',far,count,flush=True)
 with (H/'mix.json').open('x')as f:json.dump(keep,f)
if __name__=='__main__':main()

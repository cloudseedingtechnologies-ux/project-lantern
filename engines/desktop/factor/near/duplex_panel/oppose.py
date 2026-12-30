import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mirrors import *
def main():
 src=json.loads((H/'mirror.json').read_bytes())
 out=[]
 for N,pair in src:
  n=len(N)
  for x in pair:
   done=False
   for j in (42,40,38):
    if done:break
    for k in range(n-len(base(j))+1):
     a=x[:];b=x[:]
     for i,u in enumerate(base(j),k):a[i]+=u;b[i]-=u
     if not all(max(abs(j),abs(k))<=128*m for j,k,m in zip(a,b,N)):continue
     t=[11*val(c,2)*M/val(N,2)-10 for c in [a,b,[-t for t in a[::-1]],[-t for t in b[::-1]]]]
     if not(t[0]>0>t[1] and t[3]>0>t[2]):continue
     if max(abs(v)for v in t)>D(2)**-110:continue
     print(n,j,k,[round(log2(abs(w)),2)for w in t],flush=True)
     out.append([N,[a,b]])
     done=True;break
 print('total',len(out))
 with (H/'oppose.json').open('x')as f:json.dump(out,f)
if __name__=='__main__':main()

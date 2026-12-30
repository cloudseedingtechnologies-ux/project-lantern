import sys
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from pilot import *
def main():
 res=[]
 Z=json.loads((root/'z.json').read_bytes())
 for i,n,r in [(0,37,3),(0,38,2),(0,36,4),(2,38,2),(2,37,2),(2,36,3)]:
  G=Z[i][0]
  A=solve(G,[1024-abs(k)for k in y],n,r,r+4,250,34,450,600)
  for s in (False,True):
   candidates=sorted((abs(g),g>0,t,n,i)for g,t,c in A if (g>0)==s)
   if candidates:print('best',s,log(candidates[0][0]),candidates[0][2], flush=True)
   res.extend(candidates)
 with (root/'w.json').open('x')as f:json.dump(sorted(res),f)
if __name__=='__main__':main()
